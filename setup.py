import os

import setuptools

ROOT = os.path.dirname(os.path.abspath(__file__))


def _package_data():
  """Every non-Python file under ``vj4``, as package-relative paths.

  ``package_data`` patterns are expanded with a non-recursive ``glob``, so
  ``ui/templates/*.html`` silently drops ``layout/``, ``partials/`` and
  ``components/``. Walking the tree keeps nested templates, plugin templates,
  static assets and the generated ``.uibuild`` bundle in one place.
  """
  data = []
  base = os.path.join(ROOT, 'vj4')
  for dirpath, dirnames, filenames in os.walk(base):
    dirnames[:] = sorted(d for d in dirnames if d != '__pycache__')
    for filename in sorted(filenames):
      if filename.endswith(('.py', '.pyc', '.pyo')) or filename == '.DS_Store':
        continue
      rel = os.path.relpath(os.path.join(dirpath, filename), base)
      data.append(rel.replace(os.sep, '/'))
  return data


def _normalize_requirement(requirement):
  """Translate a pip style VCS URL into a PEP 508 direct reference.

  ``install_requires`` does not accept a bare ``git+https://...`` line: it
  needs a project name, e.g. ``aiomongo @ git+https://...``. The name is the
  URL's last path segment unless the URL carries an ``#egg=`` fragment.
  """
  if not requirement.startswith('git+'):
    return requirement
  if '#egg=' in requirement:
    name = requirement.split('#egg=', 1)[1].split('&', 1)[0]
  else:
    name = requirement.rstrip('/').rsplit('/', 1)[-1]
  if name.endswith('.git'):
    name = name[:-4]
  return '{0} @ {1}'.format(name, requirement)


def _requirements():
  with open(os.path.join(ROOT, 'requirements.txt'), encoding='utf-8') as f:
    return [_normalize_requirement(line.strip()) for line in f
            if line.strip() and not line.lstrip().startswith('#')]


with open(os.path.join(ROOT, 'README.md'), encoding='utf-8') as _readme:
  _long_description = _readme.read()


setuptools.setup(name='vjf',
                 version='4.0.3',
                 author='NetEssX',
                 description='VijosFramework - a framework for building web applications',
                 long_description=_long_description,
                 long_description_content_type='text/markdown',
                 license='AGPL-3.0',
                 license_files=['LICENSE'],
                 keywords='framework web aiohttp vijosframework',
                 url='https://github.com/NetEssX/VijosFramework',
                 project_urls={
                   'Homepage': 'https://github.com/NetEssX/VijosFramework',
                   'Documentation': 'https://github.com/NetEssX/VijosFramework/blob/main/USAGE.md',
                   'Source': 'https://github.com/NetEssX/VijosFramework',
                   'Issues': 'https://github.com/NetEssX/VijosFramework/issues',
                   'PyPI': 'https://pypi.org/project/vjf/',
                 },
                 python_requires='>=3.8',
                 packages=setuptools.find_packages(include=['vj4', 'vj4.*']),
                 include_package_data=True,
                 package_data={'vj4': _package_data()},
                 entry_points={
                   'console_scripts': [
                     'vjf-server=vj4.server:main',
                     'vj4-server=vj4.server:main',
                   ],
                 },
                 install_requires=_requirements())
