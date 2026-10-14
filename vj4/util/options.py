"""A command line parsing module which mimics tornado's interface."""
import argparse
import sys


class Options(object):
  _parser = argparse.ArgumentParser()
  _namespace = argparse.Namespace()
  _dirty = False

  def define(self, name, default=None, help=None):
    flag_name = '--' + name.replace('_', '-')
    flag_type = type(default)
    if flag_type is bool:
      self._parser.add_argument(flag_name, dest=name, action='store_true', help=help)
      self._parser.add_argument('--no-' + name.replace('_', '-'), dest=name, action='store_false')
      self._parser.set_defaults(**{name: default})
    else:
      self._parser.add_argument(flag_name, dest=name, default=default, type=flag_type, help=help)
    self._dirty = True

  def __getattr__(self, item):
    if self._dirty:
      self._parser.parse_known_args(args=sys.argv[1:], namespace=self._namespace)
      self._dirty = False
    return getattr(self._namespace, item)

  def is_defined(self, name):
    """Whether an option with this name has been registered via `define()`.

    Unlike `hasattr`, this is not fooled by an attribute set directly on the
    module object (e.g. `create_app(**overrides)`), so it can validate names.
    """
    return any(action.dest == name for action in self._parser._actions)

  @property
  def leftovers(self):
    _, _leftovers = self._parser.parse_known_args(args=sys.argv[1:], namespace=self._namespace)
    return _leftovers

sys.modules[__name__] = Options()
