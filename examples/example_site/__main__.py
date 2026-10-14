"""Run the example site.

From the repository root:

    python -m examples.example_site

From the `examples` directory:

    python -m example_site

Both are supported: the handler/model modules are resolved from whichever
package path the interpreter actually loaded.
"""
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

# 'examples.example_site' when run from the repo root, 'example_site' when run
# from the examples directory.
PACKAGE = __package__ or 'examples.example_site'


def main():
  app = vj4app.create_app(
      app_modules=[PACKAGE + '.handlers'],
      model_modules=[PACKAGE + '.models'],
      template_dirs=[path.join(PACKAGE_DIR, 'templates')],
      static_dirs=[path.join(PACKAGE_DIR, 'static')],
      site_name='Example Site',
      url_prefix='http://localhost:8080',
      # Point these at your registered OAuth application to enable login:
      oauth_client_id='oauth_4ad44da6344d5d1948c6e9208b386dc9',
      oauth_client_secret='25081566a779a0e7db464dd0020d15e5d942862d9dc71e4f8f40e0b54e69b055',
      oauth_auth_base='https://accounts.netessx.com',
  )
  web.run_app(app, port=8080)


if __name__ == '__main__':
  main()
