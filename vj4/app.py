import asyncio
import datetime
import importlib
import logging
from os import path

import aiohttp_sentry
import sockjs
from aiohttp import web

from vj4 import db
from vj4 import error
from vj4.model import system
from vj4.service import bus
from vj4.service import smallcache
from vj4.service import staticmanifest
from vj4.util import json
from vj4.util import locale
from vj4.util import options
from vj4.util import tools

options.define('debug', default=True, help='Enable debug mode.')
options.define('static', default=True, help='Serve static files.')
options.define('ip_header', default='', help='Header name for remote IP.')
options.define('unsaved_session_expire_seconds', default=43200,
               help='Expire time for unsaved session, in seconds.')
options.define('saved_session_expire_seconds', default=2592000,
               help='Expire time for saved session, in seconds.')
options.define('cookie_domain', default='', help='Cookie domain.')
options.define('cookie_secure', default=False, help='Enable secure cookie flag.')
options.define('url_prefix', default='https://accounts.netessx.com', help='URL prefix.')
options.define('cdn_prefix', default='/', help='CDN prefix.')

# Branding. Override these to white-label the framework for your site.
options.define('site_name', default='NetEssX',
               help='Site name, used in page titles, breadcrumbs and mail subjects.')
options.define('site_url', default='', help='Site homepage URL, used for branding links.')
options.define('logo_url', default='', help='Site logo URL.')
options.define('github_url', default='', help='Source repository URL shown in the footer.')
options.define('footer_htmls', default='',
               help='Extra footer HTML blocks, separated by newlines.')
options.define('default_avatar', default='',
               help='Fallback avatar URL for users without a gravatar.')

options.define('sentry_dsn', default='', help='Sentry integration DSN.')

# Optional infrastructure. Disable these for a simple, stateless site: with
# use_db=False there is no MongoDB connection and sessions/users/models are
# unavailable; with use_mq=False no broker connection is attempted.
options.define('use_db', default=True, help='Connect to MongoDB.')
options.define('use_mq', default=True, help='Connect to the message queue broker.')

# Imported after the options above: `vj4.template` reads option values (e.g.
# `debug`) at import time, so the options must be defined first.
from vj4 import template  # noqa: E402

_logger = logging.getLogger(__name__)

WS_MSG_HEARTBEAT = {}

# The process-wide application, set by `Application.__init__`. Handlers and the
# route decorators reach for it through `get_application()`.
_current_application = None


def get_application():
  """Return the process-wide application instance.

  Call this instead of `Application()`: the module name must keep referring to
  the class, since the factory needs to construct it (importing a handler module
  can already have built the singleton before `create_app` runs).
  """
  return _current_application


# Route registration requested before the application existed. Handler and
# plugin modules are imported by the caller *before* `create_app`, so their
# module-level `@app.route` / `@app.connection_route` must be replayed once the
# application is built.
_deferred_setup = []


def _when_application_ready(callback):
  application = get_application()
  if application is None:
    _deferred_setup.append(callback)
  else:
    callback(application)


# Navigation bar entries contributed by applications and plugins, in registration
# order. See `register_nav_item()`.
_nav_items = []


def register_nav_item(route_name, title=None, *, icon=None, priv=None,
                      group='main'):
  """Add an entry to the site navigation bar.

  Call this at import time from a handler or plugin module — it needs no
  application instance, and works regardless of import order.

  Args:
    route_name: route name, resolved with `reverse_url`; also compared against
      the current `page_name` to mark the entry active.
    title: label, translated with `_()`; defaults to `route_name`.
    icon: iconfont suffix, e.g. `'star'` renders `icon-star`.
    priv: privilege bit required to see the entry (see `vj4.model.builtin`).
    group: `'main'` for the left-hand list, `'secondary'` for the right-hand one.
  """
  _nav_items.append({'route': route_name,
                     'title': title or route_name,
                     'icon': icon,
                     'priv': priv,
                     'group': group})


def nav_items():
  """Registered navigation entries; used by `partials/nav.html`."""
  return list(_nav_items)


# Handler modules shipped by the framework, imported for their `@app.route`
# registration side effects. Applications add their own through `create_app`.
FRAMEWORK_HANDLER_MODULES = ('admin', 'home', 'i18n', 'misc', 'oauthclient', 'user')

# Framework-owned asset locations.
FRAMEWORK_STATIC_DIR = path.join(path.dirname(__file__), '.uibuild')


def _resolve_models(models):
  """Accept dotted module paths (documented API) as well as module objects."""
  resolved = []
  for model in models:
    if isinstance(model, str):
      model = importlib.import_module(model)
    resolved.append(model)
  return resolved


class SentryMiddleware(aiohttp_sentry.SentryMiddleware): # For getting a correct client IP
  async def get_extra_data(self, request):
    return {
      'request': {
        'query_string': request.query_string,
        'headers': dict(request.headers),
        'url': request.path,
        'method': request.method,
        'scheme': request.scheme,
        'env': {
          'REMOTE_ADDR': tools.get_remote_ip(request),
        }
      }
    }


class Application(web.Application):
  """The framework application.

  Construct directly with no arguments for the default (framework-only) site, or
  use `vj4.app.create_app(...)` to mount an application's own handlers, templates
  and static files on top of the framework.

  Args:
    plugins: already-imported plugin modules (see `vj4.plugins`). Importing a
      plugin is what registers its routes; the module may additionally declare
      `NAME`, `TEMPLATES_DIR`, `STATIC_DIR`, `LOCALE_DIR` and an
      `ensure_indexes()` coroutine. The first plugin declaring `STATIC_DIR` is
      served at `/<APP_STATIC_PREFIX>`, later ones at `/<APP_STATIC_PREFIX><name>/`.
    handlers: dotted module paths to import for their route registration side
      effects, when you want to list handler modules explicitly instead of
      packaging them with the rest of a plugin.
    models: dotted module paths (or modules) whose `ensure_indexes()` coroutine
      is called at startup.
    template_dirs: extra Jinja template directories, searched after the
      framework's own and before any plugin's.
    static_dirs: extra static directories. The first one is served at
      `/<APP_STATIC_PREFIX>`, later ones (including plugins') at
      `/<APP_STATIC_PREFIX><name-or-index>/`.
    locale_dirs: extra `<lang>.yaml` translation directories, merged last (so
      they override framework and plugin strings).
    include_framework_handlers: import the framework's built-in pages.
    override_framework_templates: search `template_dirs` before the framework's
      own templates, so a site can replace a built-in page by giving its
      template the same name (e.g. `home.html`, `partials/nav.html`).
  """

  def __init__(self, *, plugins=(), handlers=(), models=(),
               template_dirs=(), static_dirs=(), locale_dirs=(),
               include_framework_handlers=True,
               override_framework_templates=False):
    middlewares = []
    if options.sentry_dsn:
      middlewares.append(SentryMiddleware({
        'dsn': options.sentry_dsn,
        'environment': 'vj4',
        'debug': options.debug,
      }))

    super(Application, self).__init__(
      debug=options.debug,
      middlewares=middlewares
    )
    # Register this instance as the process-wide singleton. The name is hardcoded
    # (rather than derived from the class) so that subclasses and factory-created
    # instances still resolve here from `route()`/`connection_route()`/`_reverse_url`
    # instead of constructing a second, half-configured application.
    globals()['_current_application'] = self

    # Collect the plugin metadata up front: their directories must be known
    # before the template environment is built and static files mounted.
    # `models` is seeded here so plugin models and explicitly listed ones are
    # handled alike.
    self.plugin_names = set()
    plugin_template_dirs = []
    plugin_static_dirs = []
    plugin_locale_dirs = []
    model_modules = _resolve_models(models)
    for plugin in plugins:
      name = getattr(plugin, 'NAME', None)
      if name:
        self.plugin_names.add(name)
      plugin_templates = getattr(plugin, 'TEMPLATES_DIR', None)
      if plugin_templates:
        plugin_template_dirs.append(plugin_templates)
      plugin_static = getattr(plugin, 'STATIC_DIR', None)
      if plugin_static:
        plugin_static_dirs.append((name, plugin_static))
      plugin_locale = getattr(plugin, 'LOCALE_DIR', None)
      if plugin_locale:
        plugin_locale_dirs.append(plugin_locale)
      if hasattr(plugin, 'ensure_indexes'):
        model_modules.append(plugin)

    # Explicit directories come before plugin ones: the site's own templates win
    # over a plugin's, and its static directory takes the `/app-static/` prefix.
    if override_framework_templates:
      # The site's templates win, so it can replace built-in pages
      # (`home.html`, `partials/nav.html`, ...) by name.
      self.template_dirs = [*template_dirs,
                            template.FRAMEWORK_TEMPLATE_DIR,
                            *plugin_template_dirs]
    else:
      self.template_dirs = [template.FRAMEWORK_TEMPLATE_DIR,
                            *template_dirs,
                            *plugin_template_dirs]
    self.app_static_dirs = [(None, d) for d in static_dirs] + plugin_static_dirs

    # Translations: framework, then plugins, then the site's own directories.
    # Later files win for the same key, so a site can rebrand the framework.
    for locale_dir in [*plugin_locale_dirs, *locale_dirs]:
      locale.load_dir(locale_dir)

    # Initialize components.
    staticmanifest.init(FRAMEWORK_STATIC_DIR)
    loop = asyncio.get_event_loop()
    if options.use_db:
      loop.run_until_complete(db.init())
      loop.run_until_complete(system.setup())
      loop.run_until_complete(system.ensure_db_version())
    else:
      _logger.info('Database disabled (use_db=False); sessions, users and '
                   'models are unavailable.')
    if options.use_mq:
      # Cross-process pub/sub needs a RabbitMQ broker. A missing broker degrades
      # to same-process delivery (vj4.service.event still works) instead of
      # failing startup, so the framework is usable without that infrastructure.
      try:
        loop.run_until_complete(bus.init())
      except Exception:
        _logger.warning('Message queue unavailable; cross-process pub/sub is '
                        'disabled. Start a RabbitMQ broker to enable it.')
    smallcache.init()

    # Build the template environment before any handler can render, so it picks
    # up the configured template search path.
    template.Environment(self.template_dirs)
    environment = template.get_environment()
    environment.globals['plugin_enabled'] = plugin_enabled
    environment.globals['nav_items'] = nav_items

    # Load views: framework built-ins first. Imports must happen here (after the
    # singleton above) because module-level `@app.route` decorators call
    # `Application()`. Plugins are passed as modules and are already imported —
    # importing them is what registered their routes.
    if include_framework_handlers:
      for module in FRAMEWORK_HANDLER_MODULES:
        importlib.import_module('vj4.handler.' + module)
    # Explicit handler modules are imported for their route registration side
    # effects, exactly like plugins.
    for module in handlers:
      importlib.import_module(module)

    # Create the handlers'/plugins' indexes alongside the framework's own.
    if options.use_db:
      loop.run_until_complete(tools.ensure_all_indexes(*model_modules))

    # Replay route registrations made before this application existed (handler
    # and plugin modules are imported by the caller, so their decorators ran
    # against no application).
    for callback in _deferred_setup:
      callback(self)
    _deferred_setup.clear()

    # Serve static files. Guarded so a source checkout without a JS build, or an
    # app without a static dir, degrades instead of crashing at startup.
    if options.static:
      # Application and plugin directories first: the framework's own static
      # resource is a catch-all at '/', and aiohttp resolves resources in
      # registration order (first prefix match wins), so registering the
      # catch-all first would shadow /app-static/.
      for index, (name, static_dir) in enumerate(self.app_static_dirs):
        if not path.isdir(static_dir):
          continue
        if index == 0:
          prefix = '/' + template.APP_STATIC_PREFIX
        else:
          prefix = '/{0}{1}/'.format(template.APP_STATIC_PREFIX, name or index)
        self.router.add_static(prefix, static_dir, name='app_static_{0}'.format(index))
      if path.isdir(FRAMEWORK_STATIC_DIR):
        self.router.add_static('/', FRAMEWORK_STATIC_DIR, name='static')


def plugin_enabled(name):
  """Whether a plugin declaring `NAME = name` is enabled in this application."""
  return name in get_application().plugin_names


def create_app(*, plugins=(), handlers=(), models=(),
               template_dirs=(), static_dirs=(), locale_dirs=(),
               include_framework_handlers=True,
               override_framework_templates=False, **option_overrides):
  """Create the application, applying option overrides before initialization.

  `plugins` are already-imported modules; see `vj4.plugins` for the contract.
  `handlers` / `models` are dotted module paths for the explicit, narrower case:
  handler modules are imported to register their routes, model modules have their
  `ensure_indexes()` called.

  Option overrides must be set here (not after construction) because
  `Application.__init__` reads several of them (e.g. `debug`, `static`,
  `sentry_dsn`) while bootstrapping. Unknown names can only be detected
  afterwards: framework and application modules register their options via
  `options.define()` during initialization.
  """
  for key, value in option_overrides.items():
    setattr(options, key, value)
  application = Application(plugins=plugins,
                            handlers=handlers,
                            models=models,
                            template_dirs=template_dirs,
                            static_dirs=static_dirs,
                            locale_dirs=locale_dirs,
                            include_framework_handlers=include_framework_handlers,
                            override_framework_templates=override_framework_templates)
  unknown = sorted(key for key in option_overrides if not options.is_defined(key))
  if unknown:
    raise ValueError('Unknown option(s): {0}'.format(', '.join(unknown)))
  return application


def route(url, name):
  def decorate(handler):
    handler.NAME = handler.NAME or name
    handler.TITLE = handler.TITLE or name
    _when_application_ready(
        lambda application: application.router.add_route('*', url, handler, name=name))
    return handler

  return decorate


def connection_route(prefix, name):
  def decorate(conn):
    async def handler(msg, session):
      try:
        if msg.tp == sockjs.MSG_OPEN:
          await session.prepare()
          await session.on_open()
        elif msg.tp == sockjs.MSG_MESSAGE:
          message = json.decode(msg.data)
          if message == WS_MSG_HEARTBEAT:
            pass
          else:
            await session.on_message(**message)
        elif msg.tp == sockjs.MSG_CLOSED:
          await session.on_close()
      except error.UserFacingError as e:
        _logger.warning("Websocket user facing error: %s", repr(e))
        session.close(4000, {'error': e.to_dict()})

    class Manager(sockjs.SessionManager):
      def __init__(self, *args):
        super(Manager, self).__init__(*args)
        self.factory = conn
        self.timeout = datetime.timedelta(seconds=60)

    def setup(application):
      loop = asyncio.get_event_loop()
      sockjs.add_endpoint(application, handler, name=name, prefix=prefix,
                          manager=Manager(name, application, handler, loop))

    _when_application_ready(setup)
    return conn

  return decorate
