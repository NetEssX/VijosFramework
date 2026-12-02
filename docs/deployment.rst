部署与分发
===========

运行
----

开发：

.. code-block:: bash

   yarn build
   python -m vj4.server --debug --db-host=localhost

生产：

.. code-block:: bash

   yarn build:production
   python -m vj4.server --listen=unix:/var/run/vjf.sock --prefork=4
   # 或使用包提供的入口（发行版名为 vjf）
   vjf-server --listen=http://0.0.0.0:8888

建议前置 Nginx 反向代理。命令行参数与环境变量映射见 :doc:`application`。

用框架建站时的启动方式见 :doc:`getting-started` 的 ``run.py`` 示例：应用自己调
``create_app(...)`` 再 ``web.run_app`` ，此时 ``vjf-server`` 不是必需的。

前端产物归谁构建
----------------

这是最容易混淆的一点：``yarn build`` 是框架自己的构建。

::

   框架仓库  ──yarn build:production──▶  vj4/.uibuild/  ──python -m build──▶  wheel
                                                                                 │
   应用  ──────────────────────────  pip install 该 wheel  ─────────────────────┘
                              → 静态资源随包安装，应用侧无需 yarn

- 使用框架的应用不需要、也没有框架的 ``package.json`` 与 ``scripts/build`` 。
- 应用要写 Stylus 时才自建 webpack，产物进应用自己的静态目录（见
  :doc:`templates`，可运行示例见 ``examples/example_site/frontend/`` ）。
- 若想让应用完全不带这些文件，可把框架静态资源放 CDN：

.. code-block:: python

   create_app(cdn_prefix='https://cdn.example.com/')

打包
----

``setup.py`` 使用 ``find_packages(include=['vj4', 'vj4.*'])`` 与
``include_package_data=True`` ；``MANIFEST.in`` 递归收录模板、插件资源、翻译、生成的
常量与前端产物。分发包名为 ``vjf``，导入包名仍为 ``vj4``。

发布到 PyPI：

.. code-block:: bash

   python -m build
   python -m twine check dist/*
   python -m twine upload --repository testpypi dist/*   # 先演练
   python -m twine upload dist/*                         # 正式

上传需要 PyPI API token（``TWINE_USERNAME=__token__``）；同一版本号不能覆盖，
每次修改请先提升 ``version``。

要点：

- 分发请用 wheel：``yarn build:production`` 之后 ``python -m build`` 。直接
  ``pip install git+...`` 框架源码会得到空的静态资源，因为 ``.uibuild/`` 不在版本库
  里。
- ``vj4/constant/*.py`` 由 ``vj4/ui/constant/*.js`` 经 ``yarn build --constant``
  生成，但已提交，以便免 Node 环境安装。改过 JS 常量后请重新生成并提交。
- ``static-manifest.json`` 必须与哈希后的静态文件一起发布，否则 ``static_url`` 会
  静默回退、静态资源 404（见 :doc:`services`）。

已知限制
--------

- ``aiomongo`` 0.1.1 以 Apache-2.0 许可 vendored 到 ``vj4/_vendor/aiomongo``；
  安装时不再需要 git 或访问 GitHub。
- 分发包名为 ``vjf``（完整名 ``VijosFramework``），Python 导入包名仍为 ``vj4``；
  命令行入口为 ``vjf-server``，并保留 ``vj4-server`` 别名。
- 框架内部仍有个别只在自身 webpack 配置里成立的 stylus 别名（指向 gulp 生成的
  iconfont 产物）。这就是外部工程应注入 ``common/globals.inc.styl`` （纯变量层）
  而不是完整 ``common.inc.styl`` 的原因。

构建本文档
----------

.. code-block:: bash

   pip install -r docs/requirements.txt
   sphinx-build -b html docs docs/_build/html
   # 或
   make -C docs html

``conf.py`` 把仓库根加入 ``sys.path`` 以便 autodoc 导入 ``vj4`` ；若缺少某些运行时
依赖，可在 ``autodoc_mock_imports`` 里临时屏蔽（见该文件注释）。
