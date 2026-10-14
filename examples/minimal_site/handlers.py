"""Handlers for the minimal site (no database, no message queue)."""
from vj4 import app
from vj4.handler import base


@app.route('/', 'minimal_home')
class MinimalHomeHandler(base.Handler):
  async def get(self):
    self.render('minimal_home.html', rows=['alpha', 'beta', 'gamma'])
