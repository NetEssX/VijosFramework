插件
=====

插件是一个已导入的模块。导入它本身就是注册 —— 没有额外的注册函数。

启用
----

.. code-block:: python

   from vj4.plugins import messages

   vj4app.create_app(
       plugins=[messages],
       handlers=['my_site.handlers'],
       models=['my_site.models'],
       template_dirs=[...],
       static_dirs=[...],
       locale_dirs=[...],
   )

``plugins`` 与 ``handlers`` 、``models`` 、``*_dirs`` 可以混用：

- ``handlers`` 与 ``models`` ：只做一件事（注册路由、建索引）；
- ``plugins`` ：可分发功能包，除路由与索引外还能自带模板、静态资源与翻译。

插件契约
--------

模块可声明以下属性，全部可选：

.. list-table::
   :header-rows: 1
   :widths: 26 74

   * - 属性
     - 说明
   * - ``NAME``
     - 插件名；模板里用 ``plugin_enabled('name')`` 判断是否启用
   * - ``TEMPLATES_DIR``
     - 模板目录，追加进 Jinja 搜索路径（在应用目录之后）
   * - ``STATIC_DIR``
     - 静态目录；第一个声明者挂 ``/app-static/`` ，其余挂 ``/app-static/<NAME>/``
   * - ``LOCALE_DIR``
     - 翻译目录（``<lang>.yaml`` ），合并进框架翻译
   * - ``ensure_indexes()``
     - 协程，创建该插件的 MongoDB 索引

最小插件：

.. code-block:: python

   # my_plugin/__init__.py
   from os import path

   from . import handlers as _handlers   # 导入即注册路由
   from . import model as _model

   NAME = 'my_plugin'
   TEMPLATES_DIR = path.join(path.dirname(__file__), 'templates')


   async def ensure_indexes():
       await _model.ensure_indexes()

在模板里按启用状态显示入口：

.. code-block:: html

   {% if plugin_enabled('my_plugin') %}
     <a href="{{ reverse_url('my_plugin_page') }}">My Plugin</a>
   {% endif %}

未启用时模板不会引用不存在的路由（否则 ``reverse_url`` 会抛 ``KeyError`` ）。

内置插件：站内信
----------------

``vj4.plugins.messages`` 提供用户之间的私信：

- 路由：``/home/messages`` （名称 ``home_messages`` ）与 WebSocket 端点
  ``/home/messages-conn`` ；
- 模型：``message`` 集合（发送者、接收者、状态与回复列表）；
- 模板：``home_messages.html`` （在插件目录内）；
- 依赖：数据库；跨进程实时投递需要消息队列（无 broker 时退化为进程内）。

启用：

.. code-block:: python

   from vj4.plugins import messages
   vj4app.create_app(plugins=[messages], ...)

禁用时从 ``plugins`` 里去掉即可：路由消失（``/home/messages`` 变为 404），所有用
``plugin_enabled('messages')`` 守卫的入口（导航栏、首页侧栏、用户资料页的发私信
按钮）自动隐藏。

.. note::

   站内信的前端资源（``vj4/ui/pages/home_messages.page.js`` 与
   ``vj4/ui/components/messagepad/`` ）随框架 UI 包一起发布。页面对象按路由名匹配，
   插件未启用时自然不会命中，因此不会报错。

第三方插件
----------

插件就是一个遵循上述契约的模块，放在自己的包里即可；装上就能用：

.. code-block:: python

   import my_plugin
   vj4app.create_app(plugins=[my_plugin])

若要作为独立发行物，把它做成一个包并在 ``setup.py`` 中声明对 ``vj4`` 的依赖。
