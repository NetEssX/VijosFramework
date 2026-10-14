路由与 Handler
===============

注册路由
--------

.. code-block:: python

   from vj4 import app
   from vj4.handler import base


   @app.route('/note/{note_id}', 'note_detail')
   class NoteDetailHandler(base.Handler):
       @base.route_argument
       @base.sanitize
       async def get(self, *, note_id: str):
           self.render('note_detail.html', note_id=note_id)

装饰器在模块导入时执行。文件被 ``handlers=[...]`` 导入（或作为插件被导入）即完成
注册；即使它在 ``create_app`` 之前就被导入也没问题（框架会延迟注册）。

路由名（第二个参数）写入 ``handler.NAME`` ，并成为模板里的 ``page_name`` 与
``data-page`` 属性（前端页面对象靠它匹配）。

WebSocket 用 ``@app.connection_route(prefix, name)`` 装饰 ``base.Connection``
子类：

.. code-block:: python

   @app.connection_route('/note/ws', 'note_ws')
   class NoteConnection(base.Connection):
       async def on_open(self):
           await super(NoteConnection, self).on_open()

       async def on_message(self, **kwargs):
           self.send(**kwargs)      # 发送 JSON

       async def on_close(self):
           ...

Handler 基类
------------

.. list-table::
   :header-rows: 1
   :widths: 34 66

   * - 类
     - 说明
   * - ``Handler``
     - HTTP 请求处理器；实现 ``get()`` 与 ``post()`` 等协程方法
   * - ``OperationHandler``
     - 按请求体中的 ``operation`` 字段分派到 ``post_<operation>()``
   * - ``Connection``
     - WebSocket 处理器（``on_open`` / ``on_message`` / ``on_close`` ）

``OperationHandler`` 的典型写法（表单里带
``<input type="hidden" name="operation" value="create">`` ）：

.. code-block:: python

   @app.route('/notes/new', 'notes_new')
   class NotesNewHandler(base.OperationHandler):
       @base.require_priv(builtin.PRIV_USER_PROFILE)
       @base.require_csrf_token
       @base.sanitize
       async def post_create(self, *, title: str, content: str=''):
           await models.add(title=title, content=content, owner_uid=self.user['_id'])
           self.json_or_redirect(self.reverse_url('notes'))

可用属性
--------

.. list-table::
   :header-rows: 1
   :widths: 34 66

   * - 成员
     - 说明
   * - ``self.user``
     - 当前用户文档（未登录为 ``builtin.USER_GUEST`` ）
   * - ``self.session``
     - 会话文档（dict-like），可能为空
   * - ``self.locale``
     - 当前语言环境
   * - ``self.view_lang``
     - 当前语言代码
   * - ``self.remote_ip``
     - 客户端 IP（受 ``ip_header`` 影响）
   * - ``self.csrf_token``
     - 当前会话的 CSRF 令牌
   * - ``self.request``
     - aiohttp 请求对象
   * - ``self.response``
     - aiohttp 响应对象
   * - ``self.url``
     - 当前请求路径

常用方法：

``has_priv(priv)`` 与 ``check_priv(priv)``
   权限判断与断言（不足抛 ``PrivilegeError`` ）。

``own(doc, field='owner_uid', priv=...)``
   资源归属判断。

``update_session(*, new_saved=False, **kwargs)``
   创建或更新会话，返回会话文档。只有通过它写入的字段才会持久化，直接改
   ``self.session`` 不会保存。

``delete_session()``
   结束会话。

``render(template, **kwargs)``
   渲染 HTML 到响应；``json(obj)`` 输出 JSON；``json_or_render(t, **kw)`` 与
   ``json_or_redirect(url, **kw)`` 按请求的 ``Accept`` 决定输出。

``reverse_url(name, **kwargs)``
   由路由名生成 URL。

``redirect(url)`` 与 ``binary(data, ...)``
   302 跳转与附件下载。

``translate(text)``
   翻译（模板里是 ``_(...)`` ）。

``send_mail(mail, title, template, **kw)``
   用模板渲染并发送邮件。

``build_path(*args)``
   面包屑。

装饰器
------

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - 装饰器
     - 作用
   * - ``require_priv(priv)``
     - 校验权限，不足抛 ``PrivilegeError``
   * - ``require_csrf_token``
     - 校验请求体中的 ``csrf_token`` 字段
   * - ``route_argument``
     - 把路径参数并入 kwargs
   * - ``get_argument``
     - 把查询参数并入 kwargs
   * - ``post_argument``
     - 把表单字段并入 kwargs（协程用）
   * - ``sanitize``
     - 按函数注解做类型转换与校验，失败抛 ``InvalidArgumentError``
   * - ``limit_rate(op, period_secs, max_operations)``
     - 基于 ``opcount`` 的限流

装饰器顺序（由外到内）：``require_priv`` 、``require_csrf_token`` 、``sanitize`` ；
需要读取查询或表单参数时，在外层再加 ``get_argument`` 或 ``post_argument`` 。这与
框架内置 handler 的写法一致，可参考 ``vj4/handler/user.py`` 。

前置处理与错误
--------------

每个请求会先执行 ``HandlerBase.prepare()`` ：加载会话与用户、判断黑名单、准备语言
与 CSRF。``UserFacingError`` 的子类异常会被渲染成错误页（或 JSON），其余异常向上
抛出。常用错误见 :class:`vj4.error.UserFacingError` 的子类，如
``ValidationError`` 、``PrivilegeError`` 、``NotFoundError`` 。

权限位
------

权限定义在 ``vj4.model.builtin`` ：``PRIV_USER_PROFILE`` （已登录用户）、
``PRIV_ADMIN`` 、``PRIV_SET_PRIV`` 、``PRIV_VIEW_USER_SECRET`` 等。模板里可直接判断：

.. code-block:: html

   {% if handler.has_priv(vj4.model.builtin.PRIV_ADMIN) %}...{% endif %}

CLI
---

模型层的协程用 ``@argmethod.wrap`` 装饰后可直接以模块方式调用：

::

   python -m vj4.model.user add -1 admin dummy@example.com
   python -m vj4.model.user set_superadmin -1
   python -m vj4.model.user --pretty get -1
