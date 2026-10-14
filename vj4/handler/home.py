from vj4 import app
from vj4.model import builtin
from vj4.model.adaptor import setting
from vj4.handler import base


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
