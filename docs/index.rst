vj4 —— 建站框架
=================

``vj4`` 是一个基于 aiohttp + Jinja2 + MongoDB 的网站应用框架。它自带一套基础用户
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
