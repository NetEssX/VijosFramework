"""A locale module which mimics tornado's interface."""
import collections
import os
import os.path
import yaml

from vj4.util import options

options.define('default_locale', default='zh_CN', help='Default locale.')

_locales = {}


def _init():
  global _default_locale, VIEW_LANGS
  translation_path = os.path.join(os.path.dirname(__file__), '..', 'locale')
  langs = []
  if os.path.isdir(translation_path):
    for filename in os.listdir(translation_path):
      if not filename.endswith(".yaml"):
        continue
      with open(os.path.join(translation_path, filename), encoding='utf-8') as yaml_file:
        code = filename[:-5]
        name = yaml_file.readline()[1:].strip()
        locale = yaml.load(yaml_file, Loader=yaml.SafeLoader)
        _locales[code] = locale
        if code == options.default_locale:
          _default_locale = locale
        langs.append((code, name))
  if not _locales:
    _locales['zh_CN'] = {}
    _default_locale = {}
    langs.append(('zh_CN', 'Chinese'))
  VIEW_LANGS = collections.OrderedDict(langs)


def load_dir(translation_path):
  """Merge another directory of ``<lang>.yaml`` files into the loaded locales.

  Used for plugin ``LOCALE_DIR`` values. Keys from a later directory override
  earlier ones, so a site can add a language or rebrand the framework strings.
  """
  global _default_locale
  if not os.path.isdir(translation_path):
    return
  for filename in sorted(os.listdir(translation_path)):
    if not filename.endswith(".yaml"):
      continue
    with open(os.path.join(translation_path, filename), encoding='utf-8') as yaml_file:
      code = filename[:-5]
      name = yaml_file.readline()[1:].strip()
      data = yaml.load(yaml_file, Loader=yaml.SafeLoader) or {}
    merged = {**_locales.get(code, {}), **data}
    _locales[code] = merged
    if code == options.default_locale:
      _default_locale = merged
    if code not in VIEW_LANGS:
      VIEW_LANGS[code] = name


def get(locale_code):
  return _locales.get(locale_code, _default_locale)

_init()
