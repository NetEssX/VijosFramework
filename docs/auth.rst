认证与用户
===========

框架不包含注册与密码登录。用户通过外部 OAuth 认证服务器（NetEssX，即本框架的上游
用户管理系统）登录。

登录流程
--------

1. 用户访问 ``GET /login`` ；
2. 未登录时，框架生成 ``state`` 存入会话，302 到 ``<oauth_auth_base>/oauth/authorize`` ；
3. 用户授权后，认证服务器回调 ``GET /oauth/callback`` ，带上 ``code`` 与 ``state`` ；
4. 框架校验 ``state`` ，用 ``code`` 调 ``/oauth/token`` 换取 access token；
5. 框架调 ``/api/user/me`` 读取身份（uid、uname、mail、gravatar）；
6. 按 ``oauth_uid`` 查本地用户：存在则登录，不存在则创建（``user.add_by_oauth`` ）；
7. 建立会话并跳回首页。

涉及的路由：

.. list-table::
   :header-rows: 1
   :widths: 30 26 44

   * - 路由
     - 名称
     - 说明
   * - ``GET /login``
     - ``user_login``
     - 发起授权（已登录则跳回来源页）
   * - ``GET /oauth/callback``
     - ``oauth_callback``
     - 处理回调、换取会话
   * - ``GET /oauth/bind``
     - ``oauth_bind``
     - 已登录用户把当前账号关联到一个 OAuth 身份
   * - ``GET`` 与 ``POST /logout``
     - ``user_logout``
     - 结束会话

配置
----

.. list-table::
   :header-rows: 1
   :widths: 34 24 42

   * - 选项
     - 默认
     - 说明
   * - ``oauth_client_id``
     - ``''``
     - 认证服务器签发的 Client ID
   * - ``oauth_client_secret``
     - ``''``
     - 认证服务器签发的 Client Secret
   * - ``oauth_auth_base``
     - ``https://accounts.netessx.com``
     - 认证服务器根 URL
   * - ``oauth_redirect_uri``
     - ``''``
     - 覆盖回调地址（默认由 ``url_prefix`` 推导）
   * - ``oauth_scope``
     - ``user:profile user:email``
     - 申请的 scope，空格分隔

.. code-block:: python

   vj4app.create_app(
       ...,
       url_prefix='https://my-site.example.com',
       oauth_client_id='oauth_xxx',
       oauth_client_secret='xxx',
       oauth_auth_base='https://accounts.netessx.com',
   )

.. note::

   ``client_id`` 与 ``client_secret`` 非空即视为「已配置」；留占位值会让 ``/login``
   跳到认证服务器后以 ``invalid_client`` 失败。

用户文档
--------

本地 ``user`` 集合中，OAuth 创建的用户文档：

.. list-table::
   :header-rows: 1
   :widths: 32 18 50

   * - 字段
     - 类型
     - 说明
   * - ``_id``
     - int
     - 用户 uid，自增（``system.inc_user_counter`` ）
   * - ``uname``
     - str
     - 用户名
   * - ``uname_lower``
     - str
     - 规范化用户名（唯一索引）
   * - ``mail``
     - str
     - 邮箱
   * - ``mail_lower``
     - str
     - 规范化邮箱（稀疏索引）
   * - ``oauth_uid``
     - str
     - 认证服务器的身份 ID（稀疏唯一索引）
   * - ``gravatar``
     - str
     - 头像 URL
   * - ``priv``
     - int
     - 权限位（见 ``vj4.model.builtin`` ）
   * - ``regat``
     - datetime
     - 注册时间
   * - ``regip``
     - str
     - 注册 IP
   * - ``loginat``
     - datetime
     - 最近登录时间
   * - ``loginip``
     - str
     - 最近登录 IP

首次部署创建管理员：

::

   python -m vj4.model.user add -1 admin dummy@example.com
   python -m vj4.model.user set_superadmin -1

然后用该邮箱通过 OAuth 登录，框架会按 ``uname`` 认领这个账号并写入 ``oauth_uid`` 。

账号关联（bind）
----------------

已登录用户在 ``/oauth/bind`` 走一遍授权，即可把当前账号绑定到某个 OAuth 身份。
若该身份已被其它账号占用，会抛 ``UserAlreadyExistError`` 。底层写入是
``user.set_by_uid(uid, oauth_uid=...)`` 。

权限
----

.. list-table::
   :header-rows: 1
   :widths: 44 56

   * - 权限位
     - 含义
   * - ``PRIV_USER_PROFILE``
     - 已登录用户（默认权限）
   * - ``PRIV_ADMIN``
     - 可访问管理后台
   * - ``PRIV_SET_PRIV``
     - 可修改他人权限
   * - ``PRIV_VIEW_USER_SECRET``
     - 可查看他人私密资料
   * - ``PRIV_USER_SET_BAN``
     - 可封禁或解封用户（``/user/{uid}/set_ban``）
   * - ``PRIV_USER_SET_TITLES``
     - 可设置用户称号（``/user/{uid}/set_titles``）

设置权限：

::

   python -m vj4.model.user set_priv <uid> <int>
   python -m vj4.model.user set_superadmin <uid>

会话与 CSRF
-----------

- 会话数据存在 ``token`` 集合，浏览器只持有 ``sid`` （以及可选的 ``save`` cookie）。
- 有效期由 ``unsaved_session_expire_seconds`` （默认 12 小时）与
  ``saved_session_expire_seconds`` （默认 30 天）控制。
- 修改会话必须通过 ``await self.update_session(**kwargs)`` ；直接改 ``self.session``
  不会持久化 —— 这是移植 OAuth 代码时最常踩的坑。
- 表单需带 ``csrf_token`` 隐藏字段，handler 上加 ``@base.require_csrf_token`` ：

.. code-block:: html

   <input type="hidden" name="csrf_token" value="{{ handler.csrf_token }}">

密码相关
--------

注册、密码登录与找回密码（lostpass）全部移除，框架页面不再暴露任何密码入口；
``user.set_password`` 仅作为遗留工具保留，CLI 仍可调用。

用户管理
--------

- **封禁用户**：资料页上的操作项 ``/user/{uid}/set_ban``，切换 ``user.banned``；
  资料页与用户组件会显示「Banned」徽章。需要 ``PRIV_USER_SET_BAN``。
- **封禁闸门**：封禁是与权限位**并列**的一道检查。``HandlerBase.prepare()`` 在每个
  请求（含 WebSocket 连接）开始时检查 ``user.banned``，命中即抛
  ``error.NeedRedirect``：HTTP 请求被 302 到 ``/banned``（独立提示页），WebSocket
  连接以该错误关闭。``/banned``、``/logout``、``/login`` 三个入口豁免（见
  ``vj4.handler.base.BANNED_EXEMPT_HANDLERS``），否则被封禁的用户连登出都做不到。
- **用户称号**：在后台用户管理页 ``/admin/user`` 的「Edit Titles」里设置，对应操作
  ``set_titles``（POST，带 CSRF，字段 ``titles`` 每行一个，逗号也支持），整体覆盖
  ``user.titles``。需要 ``PRIV_USER_SET_TITLES``。称号在用户资料页右侧栏**一行一条**
  显示（纯文本，不用徽章样式，以便容纳较长的称号）。
