"""A minimal site with no database and no message queue.

From the repository root:      python -m examples.minimal_site
From the `examples` directory: python -m minimal_site

Needs neither MongoDB nor RabbitMQ (beyond the framework's own built assets).
"""
import sys
from os import path

PACKAGE_DIR = path.dirname(__file__)
REPO_ROOT = path.dirname(path.dirname(PACKAGE_DIR))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from aiohttp import web  # noqa: E402

from vj4 import app as vj4app  # noqa: E402

# 'examples.minimal_site' when run from the repo root, 'minimal_site' when run
# from the examples directory.
PACKAGE = __package__ or 'examples.minimal_site'


def main():
  app = vj4app.create_app(
      handlers=[PACKAGE + '.handlers'],
      template_dirs=[path.join(PACKAGE_DIR, 'templates')],
      site_name='Minimal Site',
      # Stateless: no MongoDB, no broker.
      use_db=False,
      use_mq=False,
      # Only this site's handlers are registered, so it owns '/'.
      include_framework_handlers=False,
  )
  web.run_app(app, port=8081)


if __name__ == '__main__':
  main()
