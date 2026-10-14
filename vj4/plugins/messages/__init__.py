"""Private messages plugin.

Enable with `create_app(plugins=[vj4.plugins.messages])`. Needs the database
(MongoDB); live delivery across processes additionally needs a message queue
broker (in-process `vj4.service.event`/`bus` fallbacks apply otherwise).

The frontend for this plugin (`vj4/ui/pages/home_messages.page.js` and the
`messagepad` components) ships with the framework's UI bundle: page objects are
keyed by route name, so with the plugin disabled they are simply never matched.
"""
from os import path

# Importing the handlers is what registers the plugin's routes.
from vj4.plugins.messages import handlers as _handlers  # noqa: F401
from vj4.plugins.messages import model as _model

NAME = 'messages'
TEMPLATES_DIR = path.join(path.dirname(__file__), 'templates')


async def ensure_indexes():
  await _model.ensure_indexes()
