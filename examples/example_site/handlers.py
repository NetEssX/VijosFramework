"""Example site handlers, exercising most of the framework's surface.

Routes:
  GET  /hello          simple render
  GET  /notes          paginated list from a custom model (util.pagination)
  POST /notes/new      OperationHandler + CSRF + privilege check (create a note)
  GET  /api/notes      JSON API (Content-Type driven)
  GET  /demo           template filters, smallcache, i18n, static helpers
  POST /demo/preview   plain Handler POST + post_argument + markdown rendering
  WS   /demo/ws        sockjs connection + in-process events (event/bus)
"""
from vj4 import app
from vj4 import error
from vj4.handler import base
from vj4.model import builtin
from vj4.service import bus
from vj4.service import event
from vj4.service import smallcache
from vj4.util import misc
from vj4.util import pagination

from examples.example_site import models

# Contribute a navigation bar entry (see docs: 扩展导航栏与覆盖内置页面).
app.register_nav_item('example_notes', title='Notes', icon='comment')

NOTE_CREATED = 'example-note-created'
VISIT_CACHE_KEY = 'example-demo-visits'

MARKDOWN_SAMPLE = """\
# Markdown rendering

The `markdown` filter runs the framework's sandboxed renderer:

- **bold**, *italic*, `code`
- inline math stays intact: $a^2 + b^2 = c^2$
- [links](https://example.com)

```python
print('hello')
```
"""


@app.route('/hello', 'example_hello')
class ExampleHelloHandler(base.Handler):
  async def get(self):
    self.render('example_hello.html')


@app.route('/notes', 'example_notes')
class ExampleNotesHandler(base.Handler):
  @base.get_argument
  @base.sanitize
  async def get(self, *, page: int=1):
    cursor = models.get_multi().sort([('create_at', -1)])
    docs, num_pages, count = await pagination.paginate(cursor, page, 10)
    self.json_or_render('example_notes.html', notes=docs, page=page,
                        num_pages=num_pages, count=count)


@app.route('/notes/new', 'example_notes_new')
class ExampleNotesNewHandler(base.OperationHandler):
  @base.require_priv(builtin.PRIV_USER_PROFILE)
  @base.require_csrf_token
  @base.sanitize
  async def post_create(self, *, title: str, content: str=''):
    if not title.strip():
      raise error.ValidationError('title')
    note = await models.add(title=title, content=content, owner_uid=self.user['_id'])
    # In-process subscribers (this worker only) get the event immediately.
    await event.publish(NOTE_CREATED, {'title': note['title'], 'id': str(note['_id'])})
    # Cross-process subscribers need a RabbitMQ broker; delivery is optional.
    try:
      await bus.publish(NOTE_CREATED, {'title': note['title'], 'id': str(note['_id'])})
    except Exception:
      pass
    self.json_or_redirect(self.reverse_url('example_notes'))


@app.route('/api/notes', 'example_api_notes')
class ExampleApiNotesHandler(base.Handler):
  async def get(self):
    docs = await models.get_multi().sort([('create_at', -1)]).limit(20).to_list()
    self.json([{'id': str(doc['_id']),
                'title': doc['title'],
                'content': doc.get('content', ''),
                'create_at': doc.get('create_at')} for doc in docs])


@app.route('/demo', 'example_demo')
class ExampleDemoHandler(base.Handler):
  async def get(self):
    visits = smallcache.get(VISIT_CACHE_KEY, 0) + 1
    smallcache.set_local(VISIT_CACHE_KEY, visits)
    self.render('example_demo.html',
                markdown_sample=MARKDOWN_SAMPLE,
                multiline_text='first line\nsecond line\nthird line',
                size_bytes=12345678,
                duration_seconds=3725,
                visits=visits,
                note_count=await models.count())


@app.route('/demo/preview', 'example_demo_preview')
class ExampleDemoPreviewHandler(base.Handler):
  """Plain Handler POST: `post_argument` merges the form body into kwargs."""

  @base.post_argument
  @base.sanitize
  async def post(self, *, text: str):
    self.json({'html': str(misc.markdown(text))})


@app.connection_route('/demo/ws', 'example_demo_ws')
class ExampleDemoConnection(base.Connection):
  """sockjs connection. `event` delivers notes created in this process."""

  async def on_open(self):
    await super(ExampleDemoConnection, self).on_open()
    event.subscribe(self.on_note_created, [NOTE_CREATED])

  async def on_note_created(self, e):
    self.send(type='note-created', data=e['value'])

  async def on_close(self):
    event.unsubscribe(self.on_note_created)
