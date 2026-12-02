from vj4._vendor import aiomongo
import functools
import yarl

from vj4.util import options

options.define('db_host', default='localhost', help='Database hostname or IP address.')
options.define('db_port', default=27017, help='Database port.')
options.define('db_name', default='users', help='Database name.')
options.define('db_username', default='', help='Database username.')
options.define('db_password', default='', help='Database password.')
options.define('db_auth_source', default='',
               help='Database name associated with the user\'s credential.')

_client = None
_db = None


def is_initialized():
  """Whether `init()` has connected successfully.

  When False, `coll()`/`fs()` raise and DB-backed features (sessions, users,
  blacklist, models) are unavailable; the framework runs as a stateless site.
  """
  return _db is not None


async def init():
  global _client, _db

  query = dict()
  if options.db_auth_source:
    query['authSource'] = options.db_auth_source
  url = yarl.URL.build(scheme='mongodb',
                       host=options.db_host,
                       path='/' + options.db_name,
                       port=options.db_port,
                       user=options.db_username if options.db_username else None,
                       password=options.db_password if options.db_password else None,
                       query=query)
  _client = await aiomongo.create_client(str(url))
  _db = _client.get_default_database()


@functools.lru_cache()
def coll(name):
  if _db is None:
    raise RuntimeError('Database is not initialized. Construct the application '
                       'with use_db=True (the default) to enable it.')
  return aiomongo.Collection(_db, name)


@functools.lru_cache()
def fs(name):
  if _db is None:
    raise RuntimeError('Database is not initialized. Construct the application '
                       'with use_db=True (the default) to enable it.')
  return aiomongo.GridFS(_db, name)
