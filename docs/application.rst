应用与配置
===========

``create_app``
--------------

.. code-block:: python

   from vj4 import app as vj4app
   from vj4.plugins import messages

   application = vj4app.create_app(
       handlers=['my_site.handlers'],   # 导入以注册路由
       models=['my_site.models'],       # 调用其 ensure_indexes()
       template_dirs=['my_site/templates'],
       static_dirs=['my_site/static'],
       locale_dirs=['my_site/locale'],
       plugins=[messages],              # 可选：可分发功能包
       include_framework_handlers=True,
       site_name='My Site',
   )

参数说明：

``handlers``
   模块路径（点分字符串）列表，在框架内置 handler 之后导入 —— 导入本身就是注册。

``models``
   模块路径或模块对象列表；启动时调用其 ``ensure_indexes()`` 协程建索引。

``template_dirs``
   额外的 Jinja 模板目录，搜索顺序在框架目录之后、插件目录之前。

``static_dirs``
   额外的静态目录。第一个挂在 ``/app-static/`` ，其余挂在 ``/app-static/<name>/`` 。

``locale_dirs``
   额外的 ``<lang>.yaml`` 翻译目录，最后加载（因此可覆盖框架与插件的文案）。

``plugins``
   已导入的插件模块（见 :doc:`plugins`）。相比 ``handlers`` 与 ``models`` ，插件还能
   自带模板、静态资源与翻译目录。

``include_framework_handlers``
   是否注册框架内置页面（首页、登录、用户、设置、管理后台等）。置 ``False`` 时只
   保留你自己的路由。

``**option_overrides``
   任意已定义的配置项，在初始化前生效；名字写错会在构造后报
   ``ValueError: Unknown option(s): ...`` 。

初始化顺序
----------

``Application.__init__`` 依次完成：

1. 注册单例（供路由装饰器解析）；
2. 收集插件元数据，合并静态、模板与翻译目录；
3. 连接 MongoDB（``use_db`` ），写入系统文档，校验数据库版本；
4. 连接消息队列（``use_mq`` ，失败只警告）；
5. 构造模板环境（Jinja）；
6. 导入框架内置 handler，再导入 ``handlers`` 列表中的模块；
7. 回放「应用构造前就已执行」的路由注册（见下）；
8. 创建模型索引；
9. 挂载静态目录：应用与插件目录先注册，框架的 ``/`` 兜底最后注册。

.. warning::

   第 9 步的顺序是必须的。aiohttp 的静态路由按注册顺序做前缀匹配，框架的 ``/``
   是兜底路由；若它先注册，``/app-static/`` 下的资源会被它吞掉并返回 404。

   第 7 步同样是必要的：handler 与插件模块常常在 ``create_app`` 之前就被调用方
   import，它们的模块级 ``@app.route`` 此时还没有应用可注册，框架会把这些注册动作
   暂存到应用构造完成后统一执行。因此导入顺序不影响结果。

单例与访问器
------------

进程内只有一个应用实例。模块内的辅助代码请使用 ``vj4.app.get_application()`` ，
而不是 ``Application()`` —— 后者始终是类本身（工厂需要能构造它）：

.. code-block:: python

   from vj4 import app

   router = app.get_application().router
   names = app.get_application().plugin_names   # 已启用插件的 NAME 集合

配置项
------

所有配置项通过 ``vj4.util.options`` 声明（``options.define(name, default=...,
help=...)`` ），既可以作为 ``create_app(**overrides)`` 传入，也可以走命令行参数
``--name`` （``vj4-server`` 启动时解析 ``sys.argv`` ）。

框架核心
~~~~~~~~

.. list-table::
   :header-rows: 1
   :widths: 34 20 46

   * - 选项
     - 默认
     - 说明
   * - ``debug``
     - ``True``
     - 调试模式（模板自动重载、错误细节）
   * - ``static``
     - ``True``
     - 是否由应用自身提供静态文件
   * - ``listen``
     - ``http://127.0.0.1:8888``
     - 监听地址（``vj4.server`` 使用）
   * - ``prefork``
     - ``1``
     - 工作进程数
   * - ``ip_header``
     - ``''``
     - 从哪个请求头取真实 IP（反向代理场景）
   * - ``url_prefix``
     - ``https://accounts.netessx.com``
     - 站点根 URL，用于邮件链接与 OAuth 回调推导
   * - ``cdn_prefix``
     - ``/``
     - 静态资源前缀（可指向 CDN）
   * - ``unsaved_session_expire_seconds``
     - ``43200``
     - 未勾选「记住我」的会话有效期
   * - ``saved_session_expire_seconds``
     - ``2592000``
     - 勾选「记住我」的会话有效期
   * - ``cookie_domain``
     - ``''``
     - Cookie 作用域
   * - ``cookie_secure``
     - ``False``
     - Cookie 的 Secure 标记
   * - ``lostpass_token_expire_seconds``
     - ``3600``
     - 找回密码令牌有效期
   * - ``use_db``
     - ``True``
     - 是否连接 MongoDB；``False`` 时无会话、无用户、无模型
   * - ``use_mq``
     - ``True``
     - 是否尝试连接消息队列
   * - ``sentry_dsn``
     - ``''``
     - Sentry DSN，设置后启用 Sentry 中间件

品牌
~~~~

.. list-table::
   :header-rows: 1
   :widths: 34 20 46

   * - 选项
     - 默认
     - 说明
   * - ``site_name``
     - ``NetEssX``
     - 站点名，用于标题、面包屑、邮件主题
   * - ``site_url``
     - ``''``
     - 站点主页 URL
   * - ``logo_url``
     - ``''``
     - 站点 Logo URL
   * - ``github_url``
     - ``''``
     - 源码仓库 URL
   * - ``footer_htmls``
     - ``''``
     - 页脚附加 HTML，按行分隔
   * - ``default_avatar``
     - ``''``
     - 无头像用户的兜底头像 URL

认证
~~~~

见 :doc:`auth`：``oauth_client_id`` 、``oauth_client_secret`` 、``oauth_auth_base`` 、
``oauth_redirect_uri`` 、``oauth_scope`` 。

数据与消息队列
~~~~~~~~~~~~~~

``db_host`` 、``db_port`` 、``db_name`` 、``db_username`` 、``db_password`` 、
``db_auth_source`` ；以及 ``mq_host`` 、``mq_vhost`` 。

邮件
~~~~

``smtp_host`` 、``smtp_port`` （默认 465）、``smtp_user`` 、``smtp_password`` 、
``smtp_use_tls`` （默认 ``True`` ，隐式 TLS；置 ``False`` 时用明文加 STARTTLS）、
``mail_from`` 。

不连数据库、不连消息队列
------------------------

.. code-block:: python

   vj4app.create_app(
       handlers=['my_site.handlers'],
       template_dirs=[...],
       use_db=False,   # 跳过 MongoDB 连接与建索引
       use_mq=False,   # 完全不尝试连接 broker
       include_framework_handlers=False,  # 只保留自己的路由（可选）
   )

- ``use_db=False`` ：会话、用户、权限、模型全部不可用，每个请求按匿名访客处理
  （``vj4.db.is_initialized()`` 为 ``False`` ）；直接调用 ``db.coll()`` 会抛
  ``RuntimeError`` 。适合纯展示站点。
- ``use_mq=False`` ：``vj4.service.event`` （进程内事件）可用，跨进程的 ``bus``
  不可用。保持默认 ``True`` 但连不上 broker 时，框架只记录警告，不阻断启动。

另见 ``examples/minimal_site`` 。

命令行
------

::

   python -m vj4.server --debug --db-host=localhost
   vj4-server --listen=unix:/var/run/vj4.sock --prefork=4

``docker-entrypoint.py`` 会把 ``VJ_`` 前缀的环境变量映射为命令行参数，例如
``VJ_DB_HOST=mongo`` 、``VJ_CMDLINE_FLAGS=--debug`` 。
