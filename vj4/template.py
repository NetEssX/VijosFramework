from os import path

import jinja2
import jinja2.ext
import jinja2.runtime

import vj4
import vj4.constant
import vj4.job
from vj4.service import staticmanifest
from vj4.util import json
from vj4.util import misc
from vj4.util import options

# Directory holding the framework's own templates. Plugins supply extra
# directories (their `TEMPLATES_DIR`) through `create_app(plugins=[...])`; they are
# searched after this one, so a plugin can add templates but not shadow these.
FRAMEWORK_TEMPLATE_DIR = path.join(path.dirname(__file__), 'ui', 'templates')

# URL prefix under which an application's own static files are served. Keep in
# sync with the mounting logic in `vj4.app`.
APP_STATIC_PREFIX = 'app-static/'

# The process-wide template environment, built by `vj4.app.Application`.
_environment = None


def get_environment():
  """Return the process-wide template environment (built during app startup)."""
  return _environment


class Undefined(jinja2.runtime.Undefined):
  def __getitem__(self, _):
    return self

  # `options.debug` is read through getattr with a default: this module may be
  # imported before the option is defined (it depends on import order), and
  # evaluating it eagerly here would raise AttributeError at import time.
  if getattr(options, 'debug', True):
    __str__ = jinja2.runtime.Undefined.__call__


class Environment(jinja2.Environment):
  def __init__(self, template_dirs=None):
    if not template_dirs:
      template_dirs = [FRAMEWORK_TEMPLATE_DIR]
    super(Environment, self).__init__(
        loader=jinja2.FileSystemLoader(list(template_dirs)),
        auto_reload=options.debug,
        autoescape=True,
        trim_blocks=True,
        undefined=Undefined)
    # Register as the process-wide singleton. The class name itself is left
    # alone, so `Environment(...)` remains callable by the factory.
    globals()['_environment'] = self

    self.globals['vj4'] = vj4
    self.globals['static_url'] = lambda s: options.cdn_prefix + staticmanifest.get(s)
    self.globals['app_static_url'] = lambda s: options.cdn_prefix + APP_STATIC_PREFIX + s
    self.globals['paginate'] = misc.paginate

    self.filters['nl2br'] = misc.nl2br
    self.filters['markdown'] = misc.markdown
    self.filters['json'] = json.encode
    self.filters['gravatar_url'] = misc.gravatar_url
    self.filters['format_size'] = misc.format_size
    self.filters['format_seconds'] = misc.format_seconds
    self.filters['base64_encode'] = misc.base64_encode
    self.filters['isdigit'] = misc.is_digit
