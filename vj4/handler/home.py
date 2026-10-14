import itertools

from bson import objectid

from vj4 import app
from vj4 import error
from vj4.model import builtin
from vj4.model import message
from vj4.model.adaptor import setting
from vj4.model import user
from vj4.handler import base
from vj4.service import bus
from vj4.util import misc


@app.route('/', 'home_main')
class HomeMainHandler(base.Handler):
  async def get(self):
    if self.has_priv(builtin.PRIV_USER_PROFILE):
      self.redirect(self.reverse_url('user_detail', uid=self.user['_id']))
    else:
      self.render('home.html')


@app.route('/home/account', 'home_account')
class HomeAccountHandler(base.Handler):
  @base.require_priv(builtin.PRIV_USER_PROFILE)
  async def get(self):
    self.render('home_settings.html', category='account', settings=setting.ACCOUNT_SETTINGS)

  @base.require_priv(builtin.PRIV_USER_PROFILE)
  @base.post_argument
  @base.require_csrf_token
  async def post(self, **kwargs):
    await self.set_settings(**kwargs)
    self.json_or_redirect(self.url)


@app.route('/home/preference', 'home_preference')
class HomePreferenceHandler(base.Handler):
  @base.require_priv(builtin.PRIV_USER_PROFILE)
  async def get(self):
    self.render('home_settings.html', category='preference', settings=setting.PREFERENCE_SETTINGS)

  @base.require_priv(builtin.PRIV_USER_PROFILE)
  @base.post_argument
  @base.require_csrf_token
  async def post(self, **kwargs):
    await self.set_settings(**kwargs)
    self.json_or_redirect(self.url)


@app.route('/home/messages', 'home_messages')
class HomeMessagesHandler(base.OperationHandler):
  def modify_udoc(self, udict, key):
    udoc = udict.get(key)
    if not udoc:
      return
    gravatar_url = misc.gravatar_url(udoc.get('gravatar'))
    if 'gravatar' in udoc and udoc['gravatar']:
      udict[key] = {**udoc,
                    'gravatar_url': gravatar_url,
                    'gravatar': ''}

  @base.require_priv(builtin.PRIV_USER_PROFILE)
  async def get(self):
    # TODO(iceboy): projection, pagination.
    mdocs = await message.get_multi(self.user['_id']).sort([('_id', -1)]).limit(50).to_list()
    udict = await user.get_dict(
        itertools.chain.from_iterable((mdoc['sender_uid'], mdoc['sendee_uid']) for mdoc in mdocs),
        fields=user.PROJECTION_PUBLIC)
    # TODO(twd2): improve here:
    for mdoc in mdocs:
      self.modify_udoc(udict, mdoc['sender_uid'])
      self.modify_udoc(udict, mdoc['sendee_uid'])
    self.json_or_render('home_messages.html', messages=mdocs, udict=udict)

  @base.require_priv(builtin.PRIV_USER_PROFILE)
  @base.require_csrf_token
  @base.sanitize
  async def post_send_message(self, *, uid: int, content: str):
    udoc = await user.get_by_uid(uid, user.PROJECTION_PUBLIC)
    if not udoc:
      raise error.UserNotFoundError(uid)
    mdoc = await message.add(self.user['_id'], udoc['_id'], content)
    # TODO(twd2): improve here:
    # projection
    sender_udoc = await user.get_by_uid(self.user['_id'], user.PROJECTION_PUBLIC)
    mdoc['sender_udoc'] = sender_udoc
    self.modify_udoc(mdoc, 'sender_udoc')
    mdoc['sendee_udoc'] = udoc
    self.modify_udoc(mdoc, 'sendee_udoc')
    if self.user['_id'] != uid:
      await bus.publish('message_received-' + str(uid), {'type': 'new', 'data': mdoc})
    self.json_or_redirect(self.url, mdoc=mdoc)

  @base.require_priv(builtin.PRIV_USER_PROFILE)
  @base.require_csrf_token
  @base.sanitize
  async def post_reply_message(self, *, message_id: objectid.ObjectId, content: str):
    mdoc, reply = await message.add_reply(message_id, self.user['_id'], content,
                                          participant_uid=self.user['_id'])
    if not mdoc:
      return error.MessageNotFoundError(message_id)
    if mdoc['sender_uid'] != mdoc['sendee_uid']:
      if mdoc['sender_uid'] == self.user['_id']:
        other_uid = mdoc['sendee_uid']
      else:
        other_uid = mdoc['sender_uid']
      mdoc['reply'] = [reply]
      await bus.publish('message_received-' + str(other_uid), {'type': 'reply', 'data': mdoc})
    self.json_or_redirect(self.url, reply=reply)

  @base.require_priv(builtin.PRIV_USER_PROFILE)
  @base.require_csrf_token
  @base.sanitize
  async def post_delete_message(self, *, message_id: objectid.ObjectId):
    await message.delete(message_id, self.user['_id'])
    self.json_or_redirect(self.url)


@app.connection_route('/home/messages-conn', 'home_messages-conn')
class HomeMessagesConnection(base.Connection):
  @base.require_priv(builtin.PRIV_USER_PROFILE)
  async def on_open(self):
    await super(HomeMessagesConnection, self).on_open()
    bus.subscribe(self.on_message_received, ['message_received-' + str(self.user['_id'])])

  async def on_message_received(self, e):
    self.send(**e['value'])

  async def on_close(self):
    bus.unsubscribe(self.on_message_received)
