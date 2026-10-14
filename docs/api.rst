API 参考
=========

以下页面由 Sphinx ``autodoc`` 从源码与 docstring 生成。构建时会把仓库根加入
``sys.path`` 并导入 ``vj4`` ，因此需要与运行时一致的依赖环境。

应用与基础设施
--------------

.. automodule:: vj4.app
   :members:

.. automodule:: vj4.db
   :members:

.. automodule:: vj4.template
   :members:

.. automodule:: vj4.server
   :members:

.. automodule:: vj4.error
   :members:

.. automodule:: vj4.mq
   :members:

Handler
-------

.. automodule:: vj4.handler.base
   :members:

.. automodule:: vj4.handler.oauthclient
   :members:

.. automodule:: vj4.handler.user
   :members:

.. automodule:: vj4.handler.home
   :members:

.. automodule:: vj4.handler.admin
   :members:

.. automodule:: vj4.handler.misc
   :members:

.. automodule:: vj4.handler.i18n
   :members:

模型
----

.. automodule:: vj4.model.user
   :members:

.. automodule:: vj4.model.token
   :members:

.. automodule:: vj4.model.system
   :members:

.. automodule:: vj4.model.builtin
   :members:

.. automodule:: vj4.model.blacklist
   :members:

.. automodule:: vj4.model.opcount
   :members:

.. automodule:: vj4.model.adaptor.setting
   :members:

服务
----

.. automodule:: vj4.service.event
   :members:

.. automodule:: vj4.service.bus
   :members:

.. automodule:: vj4.service.mailer
   :members:

.. automodule:: vj4.service.smallcache
   :members:

.. automodule:: vj4.service.staticmanifest
   :members:

.. automodule:: vj4.service.queue
   :members:

工具
----

.. automodule:: vj4.util.options
   :members:

.. automodule:: vj4.util.json
   :members:

.. automodule:: vj4.util.misc
   :members:

.. automodule:: vj4.util.pagination
   :members:

.. automodule:: vj4.util.validator
   :members:

.. automodule:: vj4.util.pwhash
   :members:

.. automodule:: vj4.util.argmethod
   :members:

.. automodule:: vj4.util.locale
   :members:

.. automodule:: vj4.util.tools
   :members:

插件
----

.. automodule:: vj4.plugins
   :members:

.. automodule:: vj4.plugins.messages
   :members:

.. automodule:: vj4.plugins.messages.handlers
   :members:

.. automodule:: vj4.plugins.messages.model
   :members:
