from vj4 import app
from vj4 import db
from vj4 import error
from vj4.model import builtin
from vj4.model import token
from vj4.model import user
from vj4.util import misc
from vj4.handler import base


@app.route('/logout', 'user_logout')
class UserLogoutHandler(base.Handler):
  @base.require_priv(builtin.PRIV_USER_PROFILE)
  async def get(self):
    self.render('user_logout.html')

  @base.require_priv(builtin.PRIV_USER_PROFILE)
  @base.post_argument
  @base.require_csrf_token
  async def post(self):
    await self.delete_session()
    self.json_or_redirect(self.referer_or_main)


@app.route('/banned', 'user_banned')
class UserBannedHandler(base.Handler):
  """The notice a banned user is redirected to; every other page sends them here.

  See `vj4.handler.base.BANNED_EXEMPT_HANDLERS`.
  """

  async def get(self):
    self.render('user_banned.html')


@app.route('/user/{uid:-?\d+}', 'user_detail')
class UserDetailHandler(base.Handler):
  @base.route_argument
  @base.sanitize
  async def get(self, *, uid: int):
    if not db.is_initialized() and uid not in (builtin.UID_SYSTEM, builtin.UID_GUEST):
      # Builtin users are available without a database; any other uid needs one.
      raise error.UserNotFoundError(uid)
    is_self_profile = self.has_priv(builtin.PRIV_USER_PROFILE) and self.user['_id'] == uid
    udoc = await user.get_by_uid(uid)
    if not udoc:
      raise error.UserNotFoundError(uid)
    sdoc = (await token.get_most_recent_session_by_uid(udoc['_id'])
            if db.is_initialized() else None)

    self.render('user_detail.html', is_self_profile=is_self_profile,
                udoc=udoc, sdoc=sdoc)


@app.route('/user/{uid:-?\d+}/set_ban', 'user_set_ban')
class UserBanHandler(base.Handler):
  """Toggle the ban flag on a user."""

  @base.require_priv(builtin.PRIV_USER_SET_BAN)
  @base.route_argument
  @base.sanitize
  async def get(self, *, uid: int):
    udoc = await user.get_by_uid(uid)
    if not udoc:
      raise error.UserNotFoundError(uid)
    status = not udoc.get('banned', False)
    await user.set_ban(uid, status)

    self.json_or_redirect(self.reverse_url('user_detail', uid=uid))


@app.route('/user/search', 'user_search')
class UserSearchHandler(base.Handler):
  def modify_udoc(self, udict, key):
    udoc = udict[key]
    gravatar_url = misc.gravatar_url(udoc.get('gravatar'))
    if 'gravatar' in udoc and udoc['gravatar']:
      udict[key] = {**udoc,
                    'gravatar_url': gravatar_url,
                    'gravatar': ''}

  @base.require_priv(builtin.PRIV_USER_PROFILE)
  @base.get_argument
  @base.route_argument
  @base.sanitize
  async def get(self, *, q: str, exact_match: bool=False):
    if exact_match:
      udocs = []
    else:
      udocs = await user.get_prefix_list(q, user.PROJECTION_PUBLIC, 20)
    try:
      udoc = await user.get_by_uid(int(q), user.PROJECTION_PUBLIC)
      if udoc:
        udocs.insert(0, udoc)
    except ValueError:
      pass
    for i in range(len(udocs)):
      self.modify_udoc(udocs, i)
    self.json(udocs)
