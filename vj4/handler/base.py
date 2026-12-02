import accept
import asyncio
import calendar
import functools
import hmac
import logging
import markupsafe
import pytz
import sockjs
from aiohttp import web
from email import utils

from vj4 import app
from vj4 import db
from vj4 import error
from vj4 import template
from vj4.model import blacklist
from vj4.model import builtin
from vj4.model import opcount
from vj4.model import token
from vj4.model import user
from vj4.model.adaptor import setting
from vj4.service import mailer
from vj4.util import json
from vj4.util import locale
from vj4.util import options
from vj4.util import tools

_logger = logging.getLogger(__name__)

# Route names a banned user may still reach: the ban notice itself, plus the way
# out (log out, or sign in with another account).
BANNED_EXEMPT_HANDLERS = ('user_banned', 'user_logout', 'user_login')


class HandlerBase(setting.SettingMixin):
  NAME = None
  TITLE = None

  locale = locale.get(options.default_locale)
  timezone = None
  user = builtin.USER_GUEST

  async def prepare(self):
    if not db.is_initialized():
      # No database: sessions, users and the blacklist are all DB-backed, so the
      # site runs as an anonymous, stateless guest.
      self.session = {}
      self.user = builtin.USER_GUEST
      self.view_lang = options.default_locale
      self.locale = locale.get(self.view_lang)
      self.datetime_stamp = _datetime_stamp
      return
    self.session = await self.update_session()
    if 'uid' in self.session:
      uid = self.session['uid']
      self.user, bdoc = await asyncio.gather(
          user.get_by_uid(uid),
          blacklist.get(self.remote_ip))
      if not self.user:
        raise error.UserNotFoundError(uid)
    else:
      bdoc = await blacklist.get(self.remote_ip)
    self.view_lang = self.session.get('view_lang', 'zh_CN')
    self.locale = locale.get(self.view_lang)
    self.datetime_stamp = _datetime_stamp
    if bdoc:
      raise error.BlacklistedError(self.remote_ip)
    # A ban is checked alongside privileges: while it is in effect the user may
    # browse nothing at all, and is redirected to the ban notice instead.
    if self.user.get('banned') and self.NAME not in BANNED_EXEMPT_HANDLERS:
      raise error.NeedRedirect(self.reverse_url('user_banned'))

  def has_priv(self, priv):
    return (priv & self.user['priv']) == priv

  def check_priv(self, priv):
    if not self.has_priv(priv):
      raise error.PrivilegeError(priv)

  def own(self, doc, field='owner_uid', priv=builtin.PRIV_NONE):
    return (doc[field] == self.user['_id']) and self.has_priv(priv)

  async def update_session(self, *, new_saved=False, **kwargs):
    """Update or create session if necessary.

    If 'sid' in cookie, the 'expire_at' field is updated.
    If 'sid' not in cookie, only create when there is extra data.

    Args:
      new_saved: use saved session on creation.
      kwargs: extra data.

    Returns:
      The session document.
    """
    if not db.is_initialized():
      # There is no store for sessions when the database is disabled. Treat the
      # request as a stateless guest instead of raising RuntimeError from the
      # token model.
      return {}
    (sid, save), session = map(self.request.cookies.get, ['sid', 'save']), None
    if not sid:
      save = new_saved
    if save:
      token_type = token.TYPE_SAVED_SESSION
      session_expire_seconds = options.saved_session_expire_seconds
    else:
      token_type = token.TYPE_UNSAVED_SESSION
      session_expire_seconds = options.unsaved_session_expire_seconds
    if sid:
      session = await token.update(sid, token_type, session_expire_seconds,
                                   **{**kwargs,
                                      'update_ip': self.remote_ip,
                                      'update_ua': self.request.headers.get('User-Agent')})
    if kwargs and not session:
      sid, session = await token.add(token_type, session_expire_seconds,
                                     **{**kwargs,
                                        'create_ip': self.remote_ip,
                                        'create_ua': self.request.headers.get('User-Agent')})
    if session:
      cookie_kwargs = {'domain': options.cookie_domain,
                       'secure': options.cookie_secure,
                       'httponly': True}
      if save:
        timestamp = calendar.timegm(session['expire_at'].utctimetuple())
        cookie_kwargs['expires'] = utils.formatdate(timestamp, usegmt=True)
        cookie_kwargs['max_age'] = session_expire_seconds
        self.response.set_cookie('save', '1', **cookie_kwargs)
      self.response.set_cookie('sid', sid, **cookie_kwargs)
    else:
      self.clear_cookies('sid', 'save')
    return session or {}

  async def delete_session(self):
    if not db.is_initialized():
      self.clear_cookies('sid', 'save')
      return
    sid, save = map(self.request.cookies.get, ['sid', 'save'])
    if sid:
      if save:
        token_type = token.TYPE_SAVED_SESSION
      else:
        token_type = token.TYPE_UNSAVED_SESSION
      await token.delete(sid, token_type)
    self.clear_cookies('sid', 'save')

  def clear_cookies(self, *names):
    for name in names:
      if name in self.request.cookies:
        self.response.set_cookie(name, '',
                                 expires=utils.formatdate(0, usegmt=True),
                                 domain=options.cookie_domain,
                                 secure=options.cookie_secure,
                                 httponly=True)

  @property
  def remote_ip(self):
    return tools.get_remote_ip(self.request)

  @property
  def csrf_token(self):
    if self.session:
      return _get_csrf_token(self.session['_id'])
    else:
      return ''

  def build_path(self, *args):
    # A standalone site may disable the framework handlers, so `home_main` is
    # not guaranteed to exist. Fall back to the site root instead of failing
    # every render with KeyError.
    try:
      home_url = self.reverse_url('home_main')
    except KeyError:
      home_url = '/'
    return [(options.site_name, home_url), *args]

  def reverse_url(self, name, **kwargs):
    return _reverse_url(name, **kwargs)

  def translate(self, text):
    return self.locale.get(text, text)

  def render_html(self, template_name, **kwargs):
    kwargs['handler'] = self
    if '_' not in kwargs:
      kwargs['_'] = self.translate
    if 'page_name' not in kwargs:
      kwargs['page_name'] = self.NAME
    if 'page_title' not in kwargs:
      kwargs['page_title'] = self.translate(self.TITLE)
    if 'path_components' not in kwargs:
      kwargs['path_components'] = self.build_path((self.translate(self.NAME), None))
    kwargs['reverse_url'] = self.reverse_url
    kwargs['datetime_span'] = functools.partial(_datetime_span, timezone=self.timezone)
    return template.get_environment().get_template(template_name).render(kwargs)

  def render_title(self, page_title=None):
    if not page_title:
      page_title = self.translate(self.TITLE or self.NAME or '')
    page_title = str(page_title)
    return page_title + ' - ' + options.site_name

  async def send_mail(self, mail, title, template_name, **kwargs):
    content = self.render_html(template_name, url_prefix=options.url_prefix, **kwargs)
    translate = self.translate
    if '_' in kwargs:
      translate = kwargs['_']
    await mailer.send_mail(mail, '{0} - {1}'.format(translate(title), options.site_name), content)


class Handler(web.View, HandlerBase):
  def __await__(self):
    try:
      self.response = web.Response()
      yield from HandlerBase.prepare(self).__await__()
      yield from super(Handler, self).__await__()
    except asyncio.CancelledError:
      raise
    except error.NeedRedirect as e:
      self.redirect(e.url)
    except error.UserFacingError as e:
      self.response.set_status(e.http_status, None)
      if isinstance(e, error.PermissionError):
        e.args = (self.translate(e.args[0]), *e.args[1:])
      if self.prefer_json:
        self.response.content_type = 'application/json'
        message = self.translate(e.message).format(*e.args)
        self.response.text = json.encode({'error': {**e.to_dict(), 'message': message}})
      else:
        self.render(e.template_name, error=e,
                    page_name='error', page_title=self.translate('error'),
                    path_components=self.build_path((self.translate('error'), None)))
      uid = self.user['_id'] if hasattr(self, 'user') else None
      _logger.warning('User facing error by %s %s %s: %s', self.url, self.remote_ip, uid, repr(e))
    except Exception as e:
      uid = self.user['_id'] if hasattr(self, 'user') else None
      _logger.error('System error by %s %s %s: %s', self.url, self.remote_ip, uid, repr(e))
      raise
    return self.response

  def render(self, template_name, **kwargs):
    self.response.content_type = 'text/html'
    self.response.headers.add('Cache-Control', 'no-store, no-cache, must-revalidate')
    self.response.headers.add('Pragma', 'no-cache')
    self.response.text = self.render_html(template_name, **kwargs)

  def json(self, obj):
    self.response.content_type = 'application/json'
    self.response.headers.add('Cache-Control', 'no-store, no-cache, must-revalidate')
    self.response.headers.add('Pragma', 'no-cache')
    self.response.text = json.encode(obj)

  async def binary(self, data, content_type='application/octet-stream', file_name=None):
    self.response = web.StreamResponse()
    self.response.content_length = len(data)
    self.response.content_type = content_type
    if file_name:
      for char in '/<>:\"\'\\|?* ':
        file_name = file_name.replace(char, '')
      self.response.headers.add('Content-Disposition',
                                'attachment; filename="{}"'.format(file_name))
    await self.response.prepare(self.request)
    await self.response.write(data)

  @property
  def prefer_json(self):
    accept_header = self.request.headers.get('Accept')
    try:
      parse_result = accept.parse(accept_header)
    except (ValueError, IndexError):
      # the accept library throws bogus exceptions
      _logger.warning('Unparsable accept header: %s', accept_header)
      return False
    for d in parse_result:
      if d.media_type == 'application/json':
        return True
      elif d.media_type == 'text/html' or d.all_types:
        return False
    return False

  @property
  def url(self):
    return self.request.path

  @property
  def referer_or_main(self):
    return self.request.headers.get('referer') or self.reverse_url('home_main')

  def redirect(self, redirect_url):
    self.response.set_status(web.HTTPFound.status_code, None)
    self.response.headers['Location'] = redirect_url

  def json_or_redirect(self, redirect_url, **kwargs):
    if self.prefer_json:
      self.json(kwargs)
    else:
      self.redirect(redirect_url)

  def json_or_render(self, template_name, **kwargs):
    if self.prefer_json:
      self.json(kwargs)
    else:
      self.render(template_name, **kwargs)

  @property
  def ui_context(self):
    return {'csrf_token': self.csrf_token,
            'cdn_prefix': options.cdn_prefix,
            'url_prefix': options.url_prefix}

  @property
  def user_context(self):
    return {'uid': self.user['_id']}


class OperationHandler(Handler):
  DEFAULT_OPERATION = 'default'

  async def post(self):
    arguments = {**await self.request.post()}
    operation = arguments.pop('operation', self.DEFAULT_OPERATION)
    try:
      method = getattr(self, 'post_' + operation)
    except AttributeError:
      raise error.InvalidOperationError(operation) from None
    await method(**arguments)


class Connection(sockjs.Session, HandlerBase):
  def __init__(self, *args, **kwargs):
    super(Connection, self).__init__(*args, **kwargs)
    self.response = web.Response()  # dummy response

  async def on_open(self):
    pass

  async def on_message(self, **kwargs):
    pass

  async def on_close(self):
    pass

  def send(self, **kwargs):
    super(Connection, self).send(json.encode(kwargs))


@functools.lru_cache(maxsize=4096)
def _get_csrf_token(session_id_binary):
  return hmac.new(b'csrf_token', session_id_binary, 'sha256').hexdigest()


@functools.lru_cache(maxsize=4096)
def _reverse_url(name, **kwargs):
  kwargs = {key: str(value) for key, value in kwargs.items()}
  if kwargs:
    return str(app.get_application().router[name].url_for(**kwargs))
  else:
    return str(app.get_application().router[name].url_for())


def _datetime_span(dt, relative=True, format='%Y-%m-%d %H:%M:%S', timezone=pytz.utc):
  # Not cached: listing pages render a distinct timestamp per row, so an
  # unbounded cache here grows with the amount of content served.
  if not dt.tzinfo:
    dt = dt.replace(tzinfo=pytz.utc)
  return markupsafe.Markup(
      '<span class="time{0}" data-timestamp="{1}">{2}</span>'.format(
          ' relative' if relative else '',
          calendar.timegm(dt.utctimetuple()),
          dt.astimezone(timezone).strftime(format)))


def _datetime_stamp(dt):
  if not dt.tzinfo:
    dt = dt.replace(tzinfo=pytz.utc)
  return calendar.timegm(dt.utctimetuple())


# Decorators
def require_priv(priv):
  def decorate(func):
    @functools.wraps(func)
    def wrapper(self, *args, **kwargs):
      self.check_priv(priv)
      return func(self, *args, **kwargs)

    return wrapper

  return decorate


def require_csrf_token(func):
  @functools.wraps(func)
  def wrapper(self, *args, **kwargs):
    expected = self.csrf_token
    if expected:
      provided = kwargs.pop('csrf_token', '')
      if not hmac.compare_digest(expected.encode('utf-8'),
                                 str(provided).encode('utf-8')):
        raise error.CsrfTokenError()
    return func(self, *args, **kwargs)

  return wrapper


def route_argument(func):
  @functools.wraps(func)
  def wrapped(self, **kwargs):
    return func(self, **{**kwargs, **self.request.match_info})

  return wrapped


def get_argument(func):
  @functools.wraps(func)
  def wrapped(self, **kwargs):
    return func(self, **{**kwargs, **self.request.query})

  return wrapped


def post_argument(coro):
  @functools.wraps(coro)
  async def wrapped(self, **kwargs):
    return await coro(self, **{**kwargs, **await self.request.post()})

  return wrapped


def limit_rate(op, period_secs, max_operations):
  def decorate(coro):
    @functools.wraps(coro)
    async def wrapped(self, **kwargs):
      await opcount.inc(op, self.remote_ip, period_secs, max_operations)
      return await coro(self, **kwargs)

    return wrapped
  return decorate


def _parse_bool(value):
  """Parse an HTML form/query boolean.

  ``bool('false')`` is True, so a plain ``bool(value)`` would turn every
  non-empty checkbox value into True. Accept the spellings browsers and HTML
  forms actually send, and reject anything else.
  """
  if isinstance(value, bool):
    return value
  if isinstance(value, int) and value in (0, 1):
    return bool(value)
  if isinstance(value, str):
    normalized = value.strip().lower()
    if normalized in ('1', 'true', 'yes', 'on'):
      return True
    if normalized in ('0', 'false', 'no', 'off', ''):
      return False
  raise ValueError('not a boolean: {0!r}'.format(value))


def sanitize(func):
  @functools.wraps(func)
  def wrapped(self, **kwargs):
    new_kwargs = {}
    for key, value in kwargs.items():
      if key not in func.__annotations__:
        # Unknown fields are dropped; the handler never sees them.
        continue
      annotation = func.__annotations__[key]
      try:
        if annotation is bool:
          new_kwargs[key] = _parse_bool(value)
        else:
          new_kwargs[key] = annotation(value)
      except Exception:
        raise error.InvalidArgumentError(key)
    return func(self, **new_kwargs)

  return wrapped
