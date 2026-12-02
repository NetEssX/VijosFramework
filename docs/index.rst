VijosFramework（vjf）—— 建站框架
========================================

``VijosFramework``（简称 ``vjf``）是一个基于 aiohttp + Jinja2 + MongoDB 的网站应用框架。它自带一套基础用户
系统（会话、CSRF、权限、OAuth 登录）、服务层（邮件、缓存、事件总线）和一套前端
资源；应用只需注册自己的 handler、模板与模型即可建站。

框架本身不包含注册与密码登录：用户通过外部 OAuth 认证服务器（NetEssX）登录。

主要能力
--------

- 应用工厂：``create_app()`` 显式注入 handler 模块、模型模块、模板 / 静态 / 翻译
  目录，以及可选插件。
- 基础用户系统：会话、CSRF、权限位、用户资料，开箱即用。
- OAuth 客户端登录：``/login`` 发起授权、``/oauth/callback`` 换取会话、
  ``/oauth/bind`` 关联账号。
- 服务层：SMTP 邮件、进程内事件、跨进程广播（RabbitMQ，可选）、小对象缓存、
  静态资源哈希清单。
- 工具库：Markdown 渲染（含 TeX 保护与白名单清洗）、分页、JSON 编解码、i18n、
  校验、口令哈希、CLI 脚手架。
- 插件机制：可选功能（如站内信）以插件模块分发，可单独启停。
- 可选基础设施：``use_db=False`` / ``use_mq=False`` 可在不连数据库、不连消息队列
  的情况下运行纯展示站点。

.. note::

   本框架由 `Vijos 4 <https://github.com/vijos/vj4>`_ 二次开发而来，并在
   `AKIOIOJ <https://github.com/Gingmzmzx/AKIOIOJ>`_ 的基础上剥离了在线评测功能。

.. toctree::
   :maxdepth: 2
   :caption: 指南

   getting-started
   application
   handlers
   templates
   data
   services
   auth
   plugins
   deployment

.. toctree::
   :maxdepth: 2
   :caption: API 参考

   api

.. toctree::
   :maxdepth: 1
   :caption: 其他

   contributing

变更记录
--------

4.0.3
~~~~~

- PyPI 页面 README 中的相对链接改为指向 GitHub 仓库的绝对链接，补充
  GitHub / PyPI / Issues 入口与 ``project_urls`` 元数据。

4.0.2
~~~~~

- 修复 wheel 漏打包 ``vj4.model.adaptor`` 的问题：该目录缺少 ``__init__.py``，
  普通 ``find_packages`` 不会收录。已补上 ``__init__.py``，安装后
  ``vjf-server`` / ``create_app()`` 可正常导入。
- 4.0.1 为不完整版本，请使用 4.0.2。

4.0.1
~~~~~

- 修复 ``use_db=False`` 时 ``/lang/{lang}`` 与 ``/user/{uid}`` 返回 500 的问题。
- 修复关闭框架内置 handler 的独立站点在渲染任意模板时因缺少 ``home_main``
  路由而 500 的问题；``build_path`` 现在回退到站点根路径，``render_title``
  也不再假设标题一定非空。
- 新增单页使用文档 ``USAGE.md``，并修正 README 中过时的
  ``app_modules`` / ``model_modules`` 参数名。
- OAuth 回调强制校验 ``state``；当用户名冲突时，拒绝把已有账号自动并入新的
  第三方身份，避免账号接管与登录 CSRF。
- 修复非法会话 cookie 导致的 ``binascii.Error``、站内信回复误报成功、
  ``bool('false')`` 被当作真、默认页脚引号错误、公告 / 页脚缺失时的
  ``KeyError``、代理头缺失时 ``remote_ip`` 为 ``None`` 等问题。
- 打包改为递归收集模板与静态资源；版本号提升为 4.0.1，声明 Python >= 3.8。
- ``create_app(models=[...])`` 现在真正支持文档中的点分模块路径，会自动
  ``importlib.import_module`` 后再建立索引。
- 新增 26 个离线回归测试（``vj4/test/test_app.py``），``setup.py`` / wheel 可正常构建。
- 分发包更名为 ``vjf``（完整名 ``VijosFramework``），新增 ``vjf-server`` 命令；
  Python 导入包名保留 ``vj4`` 以兼容已有代码。
- ``aiomongo`` 0.1.1 以 Apache-2.0 许可 vendored 到 ``vj4/_vendor/aiomongo``，
  ``install_requires`` 不再包含 git URL，可直接从 PyPI 安装。
