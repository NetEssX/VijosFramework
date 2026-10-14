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
options.define('lostpass_token_expire_seconds', default=3600,
               help='Expire time for lostpass token, in seconds.')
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

# Handler modules shipped by the framework, imported for their `@app.route`
# registration side effects. Applications add their own through `create_app`.
FRAMEWORK_HANDLER_MODULES = ('admin', 'home', 'i18n', 'misc', 'oauthclient', 'user')

# Framework-owned asset locations.
FRAMEWORK_STATIC_DIR = path.join(path.dirname(__file__), '.uibuild')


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
    app_modules: dotted module paths (or already-imported modules) to import for
      their route registration side effects, after the framework handlers.
    template_dirs: extra Jinja template directories, searched after the
      framework's own templates.
    static_dirs: extra static directories. The first is served under
      `/<APP_STATIC_PREFIX>`, additional ones under `/<APP_STATIC_PREFIX><n>/`.
  """

  def __init__(self, *, app_modules=(), template_dirs=(), static_dirs=(),
               model_modules=(), include_framework_handlers=True):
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
    globals()['Application'] = lambda: self
    globals()['_current_application'] = self

    self.template_dirs = [template.FRAMEWORK_TEMPLATE_DIR, *template_dirs]
    self.app_static_dirs = list(static_dirs)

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

    # Load views: framework built-ins first, then the application's own modules.
    # Imports must happen here (after the singleton above) because module-level
    # `@app.route` decorators call `Application()`.
    if include_framework_handlers:
      for module in FRAMEWORK_HANDLER_MODULES:
        importlib.import_module('vj4.handler.' + module)
    for module in app_modules:
      if isinstance(module, str):
        importlib.import_module(module)

    # Import the application's models and create indexes for them alongside the
    # framework's own.
    app_model_modules = []
    for module in model_modules:
      if isinstance(module, str):
        module = importlib.import_module(module)
      app_model_modules.append(module)
    if options.use_db:
      loop.run_until_complete(tools.ensure_all_indexes(*app_model_modules))

    # Serve static files. Guarded so a source checkout without a JS build, or an
    # app without a static dir, degrades instead of crashing at startup.
    if options.static:
      if path.isdir(FRAMEWORK_STATIC_DIR):
        self.router.add_static('/', FRAMEWORK_STATIC_DIR, name='static')
      for index, static_dir in enumerate(self.app_static_dirs):
        if not path.isdir(static_dir):
          continue
        if index == 0:
          prefix = '/' + template.APP_STATIC_PREFIX
        else:
          prefix = '/{0}{1}/'.format(template.APP_STATIC_PREFIX, index)
        self.router.add_static(prefix, static_dir, name='app_static_{0}'.format(index))


def create_app(*, app_modules=(), template_dirs=(), static_dirs=(),
               model_modules=(), include_framework_handlers=True, **option_overrides):
  """Create the application, applying option overrides before initialization.

  Option overrides must be set here (not after construction) because
  `Application.__init__` reads several of them (e.g. `debug`, `static`,
  `sentry_dsn`) while bootstrapping.
  """
  # Overrides are applied before construction because `Application.__init__`
  # reads several of them (e.g. `debug`, `use_db`) while bootstrapping. Unknown
  # names can only be detected afterwards: framework and application modules
  # register their options via `options.define()` during initialization.
  for key, value in option_overrides.items():
    setattr(options, key, value)
  application = Application(app_modules=app_modules,
                            template_dirs=template_dirs,
                            static_dirs=static_dirs,
                            model_modules=model_modules,
                            include_framework_handlers=include_framework_handlers)
  unknown = sorted(key for key in option_overrides if not options.is_defined(key))
  if unknown:
    raise ValueError('Unknown option(s): {0}'.format(', '.join(unknown)))
  return application


def route(url, name):
  def decorate(handler):
    handler.NAME = handler.NAME or name
    handler.TITLE = handler.TITLE or name
    Application().router.add_route('*', url, handler, name=name)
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

    loop = asyncio.get_event_loop()
    sockjs.add_endpoint(Application(), handler, name=name, prefix=prefix,
                        manager=Manager(name, Application(), handler, loop))
    return conn

  return decorate
