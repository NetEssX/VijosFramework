数据模型
=========

数据库句柄
----------

.. code-block:: python

   from vj4 import db

   await db.init()                 # 由 Application 在启动时调用（use_db=True）
   db.is_initialized()             # 是否已连接；False 时 coll/fs 会抛 RuntimeError
   coll = db.coll('example_note')  # 异步集合（aiomongo）
   bucket = db.fs('userfile')      # GridFS 桶

应用自己的模型
--------------

模型就是一个普通模块，暴露读写协程；把模块路径传给 ``create_app(models=[...])`` ，
框架会在启动时调用它的 ``ensure_indexes()`` （若存在）建索引：

.. code-block:: python

   # my_site/models.py
   import datetime

   from vj4 import db
   from vj4.util import argmethod


   def get_multi(**kwargs):
       return db.coll('example_note').find(kwargs)


   @argmethod.wrap
   async def add(title: str, content: str, owner_uid: int):
       coll = db.coll('example_note')
       doc = {'title': title, 'content': content, 'owner_uid': owner_uid,
              'create_at': datetime.datetime.utcnow()}
       result = await coll.insert_one(doc)
       doc['_id'] = result.inserted_id
       return doc


   async def ensure_indexes():
       coll = db.coll('example_note')
       await coll.create_index('owner_uid')
       await coll.create_index([('create_at', -1)])

.. code-block:: python

   vj4app.create_app(models=['my_site.models'], handlers=['my_site.handlers'], ...)

``@argmethod.wrap`` 只影响 CLI（模块作为 ``__main__`` 运行时注册子命令），不影响
普通调用；于是模型自带命令行：

::

   python -m my_site.models add "标题" "正文" 1

框架自带的模型
--------------

:mod:`vj4.model.user`
   用户：``add`` 、``add_by_oauth`` 、``get_by_uid`` 、``get_by_uname`` 、
   ``get_by_mail`` 、``get_by_oauth_uid`` 、``get_multi`` 、``get_dict`` 、
   ``set_by_uid`` 、``set_password`` 、``change_password`` 、``check_password_by_uid`` 、
   ``set_mail`` 、``set_priv`` 、``set_superadmin`` 、``set_tags`` 、``set_cheat`` 、
   ``set_commemorate`` 、``get_prefix_list`` 、``count`` 、``ensure_indexes`` ；
   投影常量 ``PROJECTION_PUBLIC`` 、``PROJECTION_VIEW`` （排除 salt 与 hash）、
   ``PROJECTION_ALL`` 。

:mod:`vj4.model.token`
   会话与一次性令牌：``add`` 、``get`` 、``update`` 、``delete`` 、
   ``get_session_list_by_uid`` 、``get_most_recent_session_by_uid`` 、``delete_by_uid`` 、
   ``delete_by_hashed_id`` ；类型常量 ``TYPE_SAVED_SESSION`` 、``TYPE_UNSAVED_SESSION`` 、
   ``TYPE_LOSTPASS`` 。

:mod:`vj4.model.system`
   全局单例文档：``setup`` 、``ensure_db_version`` 、``inc_user_counter`` 、
   ``acquire_lock`` 、``release_lock`` 、``get`` 、``set`` 、``ensure_indexes`` 。

:mod:`vj4.model.builtin`
   权限位、内置用户（``USER_SYSTEM`` 与 ``USER_GUEST`` ）、页脚文案。

:mod:`vj4.model.blacklist` 与 :mod:`vj4.model.opcount`
   IP 黑名单与限流计数。

:mod:`vj4.model.adaptor.setting`
   用户设置的声明与读写（``SETTINGS_BY_KEY`` 、``SettingMixin`` ）。

分页
----

.. code-block:: python

   from vj4.util import pagination

   async def get(self, *, page: int = 1):
       cursor = models.get_multi().sort([('create_at', -1)])
       docs, num_pages, count = await pagination.paginate(cursor, page, 10)
       self.render('notes.html', notes=docs, page=page,
                   num_pages=num_pages, count=count)

模板里用框架的分页宏：

.. code-block:: html

   {% import "components/paginator.html" as paginator with context %}
   {{ paginator.render(page, num_pages) }}

注意事项
--------

- 集合文档的 ``_id`` 是 ObjectId；``vj4.util.json`` 与模板的 ``json`` 过滤器都能
  序列化它。
- OAuth 用户文档没有 ``salt`` 与 ``hash`` 字段；``PROJECTION_VIEW`` 会排除它们，
  模板不要直接索引这两个字段。
- ``oauth_uid`` 上有稀疏唯一索引，本地创建的账号（无该字段）不会冲突。
- 时间统一存 UTC（``datetime.datetime.utcnow()`` ）；``datetime_span`` 会按用户时区
  渲染。
