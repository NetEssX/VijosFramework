import logging
import pkgutil
from os import path

from vj4.util import argmethod
from vj4.util import options

_logger = logging.getLogger(__name__)


@argmethod.wrap
async def ensure_all_indexes(*extra_modules):
  """Create indexes for every framework model, plus any extra modules passed in.

  Applications register their own models by passing plugin modules to
  `vj4.app.create_app(plugins=[...])`; a module is used only if it exposes an
  `ensure_indexes()` coroutine.
  """
  model_path = path.join(path.dirname(path.dirname(__file__)), 'model')
  for module_finder, name, ispkg in pkgutil.iter_modules([model_path]):
    if not ispkg:
      module = module_finder.find_module(name).load_module()
      if 'ensure_indexes' in dir(module):
        _logger.info('Ensuring indexes for "%s".' % name)
        await module.ensure_indexes()
  for module in extra_modules:
    if 'ensure_indexes' in dir(module):
      _logger.info('Ensuring indexes for "%s".' % module.__name__)
      await module.ensure_indexes()


def _get_peername(request):
  """The transport peer address, or None when there is no transport."""
  transport = request.transport
  if transport is None:
    return None
  peername = transport.get_extra_info('peername')
  if not peername:
    return None
  return peername[0]


def get_remote_ip(request):
  """Return the client address.

  When ``ip_header`` is configured, the first address in that header wins (the
  usual convention for a reverse proxy that appends the client address). A
  missing or empty header falls back to the transport peer address instead of
  returning None, so rate limiting and blacklists still see a usable identity.
  """
  if options.ip_header:
    addrinfo = request.headers.get(options.ip_header)
    if addrinfo:
      addrinfo = addrinfo.split(',')[0].strip()
      if addrinfo:
        return addrinfo
  return _get_peername(request)


if __name__ == '__main__':
  argmethod.invoke_by_args()
