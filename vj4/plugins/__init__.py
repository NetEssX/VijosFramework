"""Optional feature plugins.

A plugin is an already-imported module. Importing it is what registers its routes
(via module-level ``@app.route`` decorators); the module may additionally declare,
all optional:

* ``NAME`` -- plugin name, queried from templates with ``plugin_enabled(name)``.
* ``TEMPLATES_DIR`` -- template directory, appended to the Jinja search path.
* ``STATIC_DIR`` -- static directory, served at ``/app-static/`` (the first plugin
  declaring one) or ``/app-static/<NAME>/``.
* ``LOCALE_DIR`` -- translation directory merged into the framework's locales.
* ``ensure_indexes()`` -- coroutine creating the plugin's MongoDB indexes.

Enable a plugin by passing the module to ``create_app``::

    from vj4.plugins import messages
    create_app(plugins=[messages], ...)

Plugins shipped with the framework live in this package; a third-party plugin is
just a module following the same contract.
"""
