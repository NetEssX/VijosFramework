参与开发
=========

代码风格
--------

- 缩进 2 空格，行宽不超过 100 字符（与仓库既有代码一致）。
- JavaScript 遵循 `Airbnb 风格指南 <https://github.com/airbnb/javascript>`_。

本地开发
--------

.. code-block:: bash

   yarn build:watch     # 前端热重载
   python -m vj4.server --debug

前端改动由 webpack 监听；服务端代码改动需要手动重启进程。

修改常量
--------

``vj4/constant/*.py`` 由 ``vj4/ui/constant/*.js`` 生成：

.. code-block:: bash

   yarn build --constant

生成结果已提交（便于免 Node 环境安装），修改后请一并提交，避免与前端源码漂移。

测试
----

.. code-block:: bash

   python -m vj4.test            # 单元测试（部分用例需要本地 MongoDB）

新增功能时请优先补充测试；仓库内的测试位于 ``vj4/test/`` 。

文档
----

本文档使用 Sphinx：

.. code-block:: bash

   pip install -r docs/requirements.txt
   make -C docs html
   # 产物在 docs/_build/html/index.html

- 手写指南：``docs/*.rst``
- API 页面：``docs/api.rst`` 通过 ``automodule`` 自动生成，改代码时请同步补充
  docstring，而不是在文档里重复签名。

写 reST 的两个注意点（中文文档容易踩）：

- 行内字面量（双反引号）与强调标记的前后必须留空格或 ASCII 标点；紧跟汉字或全角
  标点会被 docutils 判为「start-string without end-string」。
- 标题的下划线只需不短于标题（可以更长），不必等长。

提交约定
--------

- 提交信息使用 Conventional Commits（``feat:`` / ``fix:`` / ``docs:`` /
  ``refactor:`` 等）。
- 一次提交聚焦一件事；跨模块的大改动请拆分为可独立审阅的步骤。
