"""Run the example site.

From the repository root:      python -m examples.example_site
From the `examples` directory: python -m example_site

Configuration is read from, highest precedence first:

1. real environment variables (e.g. ``VJ_OAUTH_CLIENT_ID=... python -m example_site``)
2. a ``.env`` file next to this package, or one at the repository root
3. the defaults below

See ``.env.example`` for the keys. Loading never overwrites a variable that is
already set, so a shell export always wins over the file.
"""
import os
import sys
from os import path

PACKAGE_DIR = path.dirname(__file__)
# .../<repo>/examples/example_site -> .../<repo>
REPO_ROOT = path.dirname(path.dirname(PACKAGE_DIR))
# Allow running from `examples/` without installing the framework first.
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from aiohttp import web  # noqa: E402

from vj4 import app as vj4app  # noqa: E402
from vj4.plugins import messages  # noqa: E402

# 'examples.example_site' when run from the repo root, 'example_site' when run
# from the examples directory.
PACKAGE = __package__ or 'examples.example_site'


def load_dotenv(*candidates):
  """Load the first existing ``.env`` file into ``os.environ``.

  Deliberately small parser: ``KEY=VALUE`` lines, ``#`` comments, an optional
  ``export `` prefix, and optional surrounding quotes. Variables that are
  already set in the environment are left alone.

  Returns the path that was loaded, or ``None``.
  """
  for dotenv_path in candidates:
    if not path.isfile(dotenv_path):
      continue
    with open(dotenv_path, encoding='utf-8') as dotenv:
      for line in dotenv:
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
          continue
        if line.startswith('export '):
          line = line[len('export '):]
        key, _, value = line.partition('=')
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
          value = value[1:-1]
        os.environ.setdefault(key.strip(), value)
    return dotenv_path
  return None


def env_bool(name, default=True):
  value = os.environ.get(name, '1' if default else '0')
  return value.strip().lower() not in ('0', 'false', 'no', 'off', '')


def main():
  dotenv_path = load_dotenv(path.join(PACKAGE_DIR, '.env'),
                            path.join(REPO_ROOT, '.env'))
  if dotenv_path:
    print('Loaded configuration from {0}'.format(dotenv_path))

  def env(name, default=''):
    return os.environ.get(name, default)

  app = vj4app.create_app(
      # Handlers are imported for their `@app.route` side effects; models get
      # their `ensure_indexes()` called at startup.
      handlers=[PACKAGE + '.handlers'],
      models=[PACKAGE + '.models'],
      template_dirs=[path.join(PACKAGE_DIR, 'templates')],
      static_dirs=[path.join(PACKAGE_DIR, 'static')],
      locale_dirs=[path.join(PACKAGE_DIR, 'locale')],
      # Optional feature packaged separately; drop it to disable private messages.
      plugins=[messages],
      site_name=env('VJ_SITE_NAME', 'Example Site'),
      logo_url=env('VJ_LOGO_URL',
                   'https://oj.netessx.com/components/header/header-logo-summer@2x.png?9c49817d0a'),
      url_prefix=env('VJ_URL_PREFIX', 'http://localhost:8080'),
      db_host=env('VJ_DB_HOST', 'localhost'),
      db_port=int(env('VJ_DB_PORT', '27017')),
      db_name=env('VJ_DB_NAME', 'example_site'),
      mq_host=env('VJ_MQ_HOST', 'localhost'),
      use_db=env_bool('VJ_USE_DB'),
      use_mq=env_bool('VJ_USE_MQ'),
      # OAuth credentials come from the environment so they never reach git.
      oauth_client_id=env('VJ_OAUTH_CLIENT_ID'),
      oauth_client_secret=env('VJ_OAUTH_CLIENT_SECRET'),
      oauth_auth_base=env('VJ_OAUTH_AUTH_BASE', 'https://accounts.netessx.com'),
  )
  web.run_app(app, port=int(env('VJ_PORT', '8080')))


if __name__ == '__main__':
  main()
