"""Sphinx configuration for the VijosFramework documentation.

Build with::

    pip install -r docs/requirements.txt
    sphinx-build -b html docs docs/_build/html

Autodoc imports the package from the repository root, so the build needs the
same runtime dependencies as the framework. If you only want the hand-written
pages, add the modules you are missing to ``autodoc_mock_imports`` below.
"""
import os
import sys

sys.path.insert(0, os.path.abspath('..'))

project = 'VijosFramework'
copyright = '2026, NetEssX'
author = 'NetEssX'
release = '4.0.3'
version = '4.0.3'

extensions = [
    'sphinx.ext.autodoc',
    'sphinx.ext.napoleon',
    'sphinx.ext.viewcode',
    'sphinx.ext.intersphinx',
]

# Not needed when the full environment is installed; uncomment entries to build
# the API pages without a database driver, broker client or the web server.
autodoc_mock_imports = [
    # 'aiohttp', 'aiomongo', 'aioamqp', 'sockjs', 'aiohttp_sentry',
    # 'geoip2', 'httpagentparser', 'GitPython', 'yarl',
]

autodoc_default_options = {
    'members': True,
    'undoc-members': True,
    'show-inheritance': True,
}
autodoc_member_order = 'groupwise'

intersphinx_mapping = {
    'python': ('https://docs.python.org/3', None),
    'aiohttp': ('https://docs.aiohttp.org/en/stable/', None),
    'jinja2': ('https://jinja.palletsprojects.com/en/3.1.x/', None),
}

templates_path = ['_templates']
exclude_patterns = ['_build', 'requirements.txt']

# Alabaster ships with Sphinx; `pip install furo` and set html_theme = 'furo'
# for a more modern look.
html_theme = 'furo'
html_theme_options = {
    'sidebar_hide_name': False,
    'navigation_with_keys': True,
}
html_static_path = []
html_title = 'VijosFramework'

# The framework module names are meaningful on their own (vj4.app, vj4.db, ...);
add_module_names = False
