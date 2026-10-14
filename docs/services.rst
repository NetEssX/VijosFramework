服务层
=======

概览
----

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - 模块
     - 用途
   * - :mod:`vj4.service.event`
     - 进程内事件发布与订阅
   * - :mod:`vj4.service.bus`
     - 跨进程广播（RabbitMQ）
   * - :mod:`vj4.service.mailer`
     - 发送邮件（aiosmtplib）
   * - :mod:`vj4.service.smallcache`
     - 进程内 LRU 缓存
   * - :mod:`vj4.service.staticmanifest`
     - 静态资源哈希清单
   * - :mod:`vj4.service.queue`
     - AMQP 工作队列

事件：进程内
------------

.. code-block:: python

   from vj4.service import event

   NOTE_CREATED = 'example-note-created'


   async def on_note_created(e):
       print(e['value'])          # {'title': ..., 'id': ...}


   event.subscribe(on_note_created, [NOTE_CREATED])
   await event.publish(NOTE_CREATED, {'title': 'hello'})
   event.unsubscribe(on_note_created)

不需要任何外部服务，适合同进程内的模块解耦，以及 WebSocket 推送。

广播：跨进程
------------

``bus`` 走 RabbitMQ，语义与 ``event`` 相同，但事件能送到其它 worker：

.. code-block:: python

   from vj4.service import bus

   bus.subscribe(on_note_created, [NOTE_CREATED])
   await bus.publish(NOTE_CREATED, {'title': 'hello'})

- ``use_mq=False`` 时完全不连接；保持默认但连不上 broker 时框架只记录警告，启动
  不受影响，此时只有 ``event`` 可用。
- 订阅需在 ``bus.init()`` 之后注册；``Application.__init__`` 已完成初始化，模型与
  handler 内的订阅可直接进行（示例见 ``vj4/plugins/messages`` ）。

缓存
----

.. code-block:: python

   from vj4.service import smallcache

   visits = smallcache.get('example-demo-visits', 0) + 1
   smallcache.set_local('example-demo-visits', visits)

- ``get`` 与 ``set_local`` 做深拷贝；``get_direct`` 与 ``set_local_direct`` 不做。
- 容量由 ``smallcache_max_entries`` （默认 64）控制，LRU 淘汰。
- ``unset_global(key)`` 通过 ``bus`` 让其它进程也失效该键（需要 broker）。

邮件
----

.. code-block:: python

   from vj4.service import mailer

   await mailer.send_mail('user@example.com', 'Subject', '<p>hi</p>')

handler 里更常用 ``self.send_mail(mail, title, template, **kwargs)`` ：先用模板渲染
正文，再交给 ``mailer`` 发送。失败抛 ``vj4.error.SendMailError`` 。

SMTP 配置见 :doc:`application`。

静态资源清单
------------

.. code-block:: python

   from vj4.service import staticmanifest

   staticmanifest.init('/path/to/.uibuild')
   staticmanifest.get('vj4.css')      # 'vj4.css?<hash>'（清单缺失时原样返回）

模板里的 ``static_url`` 与 ``app_static_url`` 已封装它。

.. warning::

   ``staticmanifest`` 在清单缺失时会静默回退到原名。因此打包分发时务必让
   ``vj4/.uibuild/static-manifest.json`` 与哈希文件一起发布，否则会出现「页面能
   打开、静态资源全部 404」。

工作队列
--------

.. code-block:: python

   from vj4.service import queue

   await queue.publish('my-task', payload='...')
   await queue.consume('my-task', on_message)

需要 RabbitMQ，适合异步任务。
