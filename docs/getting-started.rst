快速开始
=========

环境要求
--------

- Python 3.8+
- MongoDB 3.0+（可用 ``use_db=False`` 关闭）
- Node.js 10+ 与 Yarn —— 仅在构建框架前端时需要
- RabbitMQ（可选，仅跨进程实时推送需要）

安装
----

从源码安装（开发推荐）：

.. code-block:: bash

   pip install -r requirements.txt
   pip install -e .

或使用构建产物：

.. code-block:: bash

   yarn build:production
   python -m build
   pip install dist/vj4-*.whl

.. note::

   依赖中的 ``aiomongo`` 未发布到 PyPI，以 git URL 声明，安装需要 git 访问权限。
   ``requirements.txt`` 中的 ``aioamqp`` 只在用到跨进程广播时才真正需要。

构建前端产物
------------

框架的 CSS/JS 由 ``vj4/ui`` 经 webpack 构建到 ``vj4/.uibuild`` ：

.. code-block:: bash

   yarn build            # 开发
   yarn build:watch      # 监听
   yarn build:production # 生产（文件名带 hash）

这一步只在框架仓库里执行；用框架建站的应用不需要跑它（详见 :doc:`deployment`）。

第一个站点
----------

应用的包本身就是「插件」：导入它即注册路由，目录通过 ``create_app`` 显式传入。

.. code-block:: python

   # my_site/__init__.py
   from vj4 import app
   from vj4.handler import base


   @app.route('/hello', 'hello')
   class HelloHandler(base.Handler):
       async def get(self):
           self.render('hello.html')

.. code-block:: html

   <!-- my_site/templates/hello.html -->
   {% extends "layout/basic.html" %}
   {% block content %}
   <div class="section"><div class="section__body typo">
     <h1>Hello</h1>
   </div></div>
   {% endblock %}

.. code-block:: python

   # run.py
   from os import path

   from aiohttp import web

   from vj4 import app as vj4app

   HERE = path.dirname(__file__)

   web.run_app(
       vj4app.create_app(
           handlers=['my_site'],
           template_dirs=[path.join(HERE, 'my_site', 'templates')],
           site_name='My Site',
       ),
       port=8080,
   )

准备数据库后启动：

.. code-block:: bash

   docker run -d -p 127.0.0.1:27017:27017 mongo:4.4
   python run.py

运行示例站
----------

仓库里有两个可直接运行的示例：

``examples/example_site``
   覆盖框架的大部分能力（自定义模型与分页、CSRF、JSON 接口、模板过滤器、缓存与
   事件、WebSocket、站点自有 locale 与 Stylus 构建、站内信插件）。

``examples/minimal_site``
   最小站点：不连 MongoDB、不连消息队列，只有一个页面。

.. code-block:: bash

   cd examples
   python -m example_site     # http://127.0.0.1:8080/
   python -m minimal_site     # http://127.0.0.1:8081/

目录结构
--------

::

   vj4/
   ├── app.py            # 应用工厂 create_app / Application / 路由装饰器
   ├── server.py         # 命令行入口 vj4-server
   ├── db.py error.py template.py mq.py
   ├── constant/         # 由 vj4/ui/constant/*.js 生成（已提交，便于免构建安装）
   ├── handler/          # base + 内置 handler
   ├── model/            # 数据模型
   ├── plugins/          # 可选功能插件（如 messages）
   ├── service/          # bus / event / mailer / smallcache / staticmanifest
   ├── util/             # options / json / misc / pagination / validator ...
   ├── locale/           # 框架自带翻译
   └── ui/               # 前端：templates / components / pages / static
   docs/                 # 本文档
   examples/             # 示例站

创建管理员
----------

.. code-block:: bash

   python -m vj4.model.user add -1 admin dummy@example.com
   python -m vj4.model.user set_superadmin -1

之后用该账号的邮箱通过 OAuth 登录即可（见 :doc:`auth`）。
