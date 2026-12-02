"""OAuth 2.0 client login against an external NetEssX auth server.

This is the framework's authentication entry point. It replaces local
registration and password login: instead of collecting credentials, the site
redirects to the auth server's authorization endpoint, exchanges the returned
code for an access token, and reads the identity from the auth server's API.

Routes:
  GET /login            user_login     start the flow (redirect to auth server)
  GET /oauth/callback   oauth_callback handle the redirect back
  GET /oauth/bind       oauth_bind     link the current account to an identity
"""
import asyncio
import datetime
import hmac
import logging
import secrets
from urllib import parse

import aiohttp

from vj4 import app
from vj4 import error
from vj4.model import builtin
from vj4.model import user
from vj4.util import options
from vj4.handler import base

_logger = logging.getLogger(__name__)

options.define('oauth_client_id', default='',
               help='OAuth client ID issued by the auth server.')
options.define('oauth_client_secret', default='',
               help='OAuth client secret issued by the auth server.')
options.define('oauth_auth_base', default='https://accounts.netessx.com',
               help='Base URL of the OAuth auth server.')
options.define('oauth_redirect_uri', default='',
               help='Override the derived OAuth redirect URI (defaults to '
                    '<url_prefix>/oauth/callback).')
options.define('oauth_scope', default='user:profile user:email',
               help='Space-separated OAuth scopes to request.')


def _oauth_configured():
  return bool(options.oauth_client_id and options.oauth_client_secret)


def _oauth_redirect_uri():
  if options.oauth_redirect_uri:
    return options.oauth_redirect_uri
  return options.url_prefix.rstrip('/') + '/oauth/callback'


def _build_oauth_url(state):
  params = {
    'client_id': options.oauth_client_id,
    'redirect_uri': _oauth_redirect_uri(),
    'response_type': 'code',
    'scope': options.oauth_scope,
    'state': state,
  }
  return options.oauth_auth_base.rstrip('/') + '/oauth/authorize?' + parse.urlencode(params)


@app.route('/login', 'user_login')
class OAuthLoginHandler(base.Handler):
  """Start the OAuth flow. Rendered as a link target by the nav/login dialog."""

  async def get(self):
    if self.has_priv(builtin.PRIV_USER_PROFILE):
      self.redirect(self.referer_or_main)
      return
    if not _oauth_configured():
      raise error.UserFacingError('OAuth is not configured.')
    state = secrets.token_urlsafe(32)
    # Persisted through update_session; a bare `self.session[...] = ...` would not
    # survive the redirect back from the auth server.
    await self.update_session(oauth_state=state, oauth_bind=False)
    self.redirect(_build_oauth_url(state))


@app.route('/oauth/bind', 'oauth_bind')
class OAuthBindHandler(base.Handler):
  """Link the currently signed-in account to an external identity."""

  @base.require_priv(builtin.PRIV_USER_PROFILE)
  async def get(self):
    if not _oauth_configured():
      raise error.UserFacingError('OAuth is not configured.')
    state = secrets.token_urlsafe(32)
    await self.update_session(oauth_state=state, oauth_bind=True)
    self.redirect(_build_oauth_url(state))


@app.route('/oauth/callback', 'oauth_callback')
class OAuthCallbackHandler(base.Handler):
  """Handle the redirect back from the auth server and sign the user in."""

  async def get(self):
    error_param = self.request.query.get('error')
    if error_param:
      _logger.warning('OAuth authorization denied: %s', error_param)
      raise error.UserFacingError('Authorization was denied: {0}.'.format(error_param))

    code = self.request.query.get('code')
    if not code:
      raise error.ValidationError('code')

    # The state is the only CSRF protection on the callback. It must be present
    # in the session and match exactly; accepting a missing session state would
    # let an attacker log a victim into the attacker's account (login CSRF).
    state = self.request.query.get('state', '')
    saved_state = self.session.get('oauth_state')
    if (not saved_state or not state
        or not hmac.compare_digest(str(state).encode('utf-8'),
                                   str(saved_state).encode('utf-8'))):
      _logger.warning('OAuth state mismatch or missing')
      raise error.ValidationError('state')
    binding = bool(self.session.get('oauth_bind'))
    await self.update_session(oauth_state='', oauth_bind=False)

    token_data = await self._exchange_code(code)
    access_token = token_data.get('access_token')
    if not access_token:
      _logger.error('OAuth token exchange failed: %s', token_data)
      raise error.UserFacingError('Failed to obtain access token.')

    user_data = await self._fetch_user_info(access_token)
    if not user_data or 'uid' not in user_data:
      _logger.error('Failed to fetch user info: %s', user_data)
      raise error.UserFacingError('Failed to fetch user info.')

    oauth_uid = str(user_data['uid'])

    if binding:
      if not self.has_priv(builtin.PRIV_USER_PROFILE):
        raise error.PrivilegeError(builtin.PRIV_USER_PROFILE)
      existing = await user.get_by_oauth_uid(oauth_uid)
      if existing and existing['_id'] != self.user['_id']:
        raise error.UserAlreadyExistError(oauth_uid)
      await user.set_by_uid(self.user['_id'], oauth_uid=oauth_uid)
      self.redirect(self.reverse_url('user_detail', uid=self.user['_id']))
      return

    udoc = await user.get_by_oauth_uid(oauth_uid)
    if udoc:
      uid = udoc['_id']
      if user_data.get('gravatar'):
        await user.set_by_uid(uid, gravatar=user_data['gravatar'])
    else:
      uid = await self._provision_user(oauth_uid, user_data)

    await asyncio.gather(
        user.set_by_uid(uid, loginat=datetime.datetime.utcnow(), loginip=self.remote_ip),
        self.update_session(new_saved=True, uid=uid))
    self.redirect(self.reverse_url('home_main'))

  async def _provision_user(self, oauth_uid, user_data):
    """Create a local user for a first-time OAuth identity, or adopt the
    existing account that already holds this uname."""
    try:
      return await user.add_by_oauth(
          oauth_uid=oauth_uid,
          uname=user_data.get('uname', ''),
          mail=user_data.get('mail', ''),
          gravatar=user_data.get('gravatar') or options.default_avatar,
          regip=self.remote_ip)
    except error.UserAlreadyExistError:
      # A concurrent first login may have just created this identity; reuse it.
      udoc = await user.get_by_oauth_uid(oauth_uid)
      if udoc:
        return udoc['_id']
      udoc = await user.get_by_uname(user_data.get('uname', ''))
      if not udoc:
        raise
      existing_oauth_uid = udoc.get('oauth_uid')
      if existing_oauth_uid:
        # Never sign in to an account that is already linked to a different
        # OAuth identity: that would be account takeover via a uname collision.
        if existing_oauth_uid != oauth_uid:
          raise error.UserAlreadyExistError(udoc.get('uname', ''))
        return udoc['_id']
      await user.set_by_uid(udoc['_id'], oauth_uid=oauth_uid)
      return udoc['_id']

  async def _exchange_code(self, code):
    url = options.oauth_auth_base.rstrip('/') + '/oauth/token'
    data = {
      'grant_type': 'authorization_code',
      'code': code,
      'redirect_uri': _oauth_redirect_uri(),
      'client_id': options.oauth_client_id,
      'client_secret': options.oauth_client_secret,
    }
    async with aiohttp.ClientSession() as session:
      async with session.post(url, data=data,
                              headers={'Accept': 'application/json'}) as resp:
        if resp.status != 200:
          _logger.error('OAuth token exchange failed with HTTP %s: %s',
                        resp.status, await resp.text())
          return {}
        try:
          return await resp.json()
        except Exception:
          _logger.exception('OAuth token endpoint returned invalid JSON')
          return {}

  async def _fetch_user_info(self, access_token):
    url = options.oauth_auth_base.rstrip('/') + '/api/user/me'
    headers = {'Authorization': 'Bearer ' + access_token,
               'Accept': 'application/json'}
    async with aiohttp.ClientSession() as session:
      async with session.get(url, headers=headers) as resp:
        if resp.status != 200:
          _logger.error('Failed to fetch user info: %s', await resp.text())
          return {}
        try:
          return await resp.json()
        except Exception:
          _logger.exception('OAuth user endpoint returned invalid JSON')
          return {}
