"""Run the example site.

From the repository root:      python -m examples.example_site
From the `examples` directory: python -m example_site

Everything the site needs is listed explicitly in `create_app(...)`: handler and
model modules, template/static/locale directories, and the optional
private-messages plugin.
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


def main():
  app = vj4app.create_app(
      # Handlers are imported for their `@app.route` side effects; models get
      # their `ensure_indexes()` called at startup.
      handlers=[PACKAGE + '.handlers'],
      models=[PACKAGE + '.models'],
      template_dirs=[path.join(PACKAGE_DIR, 'templates')],
      static_dirs=[path.join(PACKAGE_DIR, 'static')],
      locale_dirs=[path.join(PACKAGE_DIR, 'locale')],
      # Optional feature packaged separately; drop it to disable private messages.
      # plugins=[messages],
      site_name='Example Site',
      logo_url='https://oj.netessx.com/components/header/header-logo-summer@2x.png?9c49817d0a',
      url_prefix='http://localhost:8080',
      # OAuth credentials come from the environment so they never reach git:
      #   export VJ_OAUTH_CLIENT_ID=... VJ_OAUTH_CLIENT_SECRET=...
      oauth_client_id=os.environ.get('VJ_OAUTH_CLIENT_ID', ''),
      oauth_client_secret=os.environ.get('VJ_OAUTH_CLIENT_SECRET', ''),
      oauth_auth_base=os.environ.get('VJ_OAUTH_AUTH_BASE',
                                     'https://accounts.netessx.com'),
  )
  web.run_app(app, port=8080)


if __name__ == '__main__':
  main()
