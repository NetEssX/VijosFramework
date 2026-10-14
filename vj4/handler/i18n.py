from vj4 import app
from vj4.handler import base


@app.route('/lang/{lang}', 'language_set')
class LanguageHandler(base.Handler):
  @base.route_argument
  @base.sanitize
  async def get(self, *, lang: str):
    if lang in ('zh_CN', 'en_US', 'zh_TW'):
      await self.update_session(view_lang=lang)
    self.json_or_redirect(self.referer_or_main)
