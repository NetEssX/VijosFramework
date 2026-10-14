"""A custom model for the example site.

Demonstrates the framework's data layer:

- `vj4.db.coll(name)` returns an async MongoDB collection (aiomongo).
- `@argmethod.wrap` turns a coroutine into a CLI subcommand when the module is
  run as `python -m examples.example_site.models ...`.
- `ensure_indexes()` is auto-discovered: register this module with
  `create_app(model_modules=['examples.example_site.models'])` and its indexes
  are created at startup together with the framework's own.
"""
import datetime

from bson import objectid

from vj4 import db
from vj4.util import argmethod


def get_multi(**kwargs):
  """Return a cursor over notes. Returns the raw cursor for pagination."""
  return db.coll('example_note').find(kwargs)


@argmethod.wrap
async def add(title: str, content: str, owner_uid: int):
  """Insert a note and return the stored document."""
  coll = db.coll('example_note')
  doc = {'title': title,
         'content': content,
         'owner_uid': owner_uid,
         'create_at': datetime.datetime.utcnow()}
  result = await coll.insert_one(doc)
  doc['_id'] = result.inserted_id
  return doc


@argmethod.wrap
async def get(note_id: str):
  """Fetch one note by its hexadecimal id."""
  coll = db.coll('example_note')
  return await coll.find_one({'_id': objectid.ObjectId(note_id)})


@argmethod.wrap
async def count(**kwargs):
  return await db.coll('example_note').find(kwargs).count()


async def ensure_indexes():
  coll = db.coll('example_note')
  await coll.create_index('owner_uid')
  await coll.create_index([('create_at', -1)])


if __name__ == '__main__':
  argmethod.invoke_by_args()
