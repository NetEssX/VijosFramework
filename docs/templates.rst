模板、翻译与静态资源
=====================

模板
----

模板目录由 ``create_app(template_dirs=[...])`` 传入，搜索顺序是：

1. 框架内置模板（``vj4/ui/templates`` ）
2. ``template_dirs`` 中的应用模板
3. 各插件的 ``TEMPLATES_DIR``

因此应用与插件可以新增模板，但不会覆盖框架的同名模板。应用模板通常继承框架布局：

.. code-block:: html

   {% extends "layout/basic.html" %}
   {% block content %}
   <div class="section">
     <div class="section__header"><h1 class="section__title">Notes</h1></div>
     <div class="section__body typo">{{ note['content'] }}</div>
   </div>
   {% endblock %}

可选布局：

``layout/html5.html``
   最底层页面骨架（head、资源引用、``UiContext`` 与 ``UserContext`` 注入）。

``layout/basic.html``
   常规站点布局：导航、页头、页脚、移动端菜单。

``layout/immersive.html``
   沉浸式（全屏）布局。

``layout/simple.html``
   无导航与页脚的空白布局，适合纯静态页面。

``layout/home_base.html`` 与 ``layout/wiki_base.html``
   带侧边栏的两栏布局。

模板全局
--------

``vj4``
   框架包本身，用于访问 ``vj4.model.builtin.*`` 与 ``vj4.util.options.*`` 。

``static_url(name)``
   框架静态资源 URL（经 ``cdn_prefix`` 与哈希清单解析）。

``app_static_url(name)``
   应用与插件静态资源 URL，指向 ``/app-static/`` 。

``plugin_enabled(name)``
   插件是否启用（见 :doc:`plugins`）。

``paginate(page, num_pages)``
   分页迭代器，配合 ``components/paginator.html`` 的 ``render`` 宏使用。

``handler``
   当前 handler 实例。

``render_html`` 还会注入：``_`` （翻译）、``page_name`` 、``page_title`` 、
``reverse_url`` 、``datetime_span`` 、``path_components`` 。

扩展导航栏与覆盖内置页面
------------------------

导航栏（``partials/nav.html``）是框架模板，应用不能直接改它；改为注册条目：

.. code-block:: python

   from vj4 import app

   # 在 handler 或插件模块的顶层调用，导入即生效
   app.register_nav_item('example_notes', title='Notes', icon='comment')

参数：

- ``route_name``：路由名，用于 ``reverse_url``，并与当前 ``page_name`` 比较以高亮；
- ``title``：标签，走 ``_()`` 翻译，默认用路由名；
- ``icon``：iconfont 名，如 ``'star'`` 渲染为 ``icon-star``；
- ``priv``：所需权限位（缺省对所有人生效）；
- ``group``：``'main'`` 左侧列表，``'secondary'`` 右侧列表。

条目在模板里通过 Jinja 全局 ``nav_items()`` 渲染，因此也能在自定义模板中复用：

.. code-block:: html

   {% for item in nav_items() %}{{ _(item.title) }}{% endfor %}

要改框架内置页面本身，用 ``override_framework_templates=True``：此时
``template_dirs`` 排在框架目录之前，应用可以按同名覆盖框架模板（例如 ``home.html``、
``layout/basic.html``、``partials/nav.html``）。

.. code-block:: python

   create_app(..., template_dirs=['my_site/templates'],
              override_framework_templates=True)

.. warning::

   覆盖框架模板意味着框架升级时那份模板不再自动更新。只覆盖确实要改的那几个，
   其余尽量用 ``{% extends %}`` 继承框架版本。

过滤器
------

.. list-table::
   :header-rows: 1
   :widths: 26 74

   * - 过滤器
     - 说明
   * - ``markdown``
     - 渲染 Markdown（TeX 保护、bleach 白名单清洗、iframe sandbox）
   * - ``nl2br``
     - 转义并把换行变成 ``<br>``
   * - ``json``
     - JSON 编码（支持 ObjectId 与 datetime）
   * - ``gravatar_url``
     - 头像 URL（空值回落到 ``default_avatar`` ）
   * - ``format_size``
     - 人类可读的字节数
   * - ``format_seconds``
     - ``HH:MM:SS``
   * - ``base64_encode`` 与 ``isdigit``
     - 辅助

国际化（locale）
----------------

界面文案通过 ``_('English source string')`` 翻译，键就是英文原文。

站点自带翻译放在包内的 ``locale/`` 目录，并在 ``create_app`` 中声明
``locale_dirs=[path.join(HERE, 'locale')]`` 。文件格式：

.. code-block:: yaml

   #简体中文
   'Notes': 笔记
   'Create': 新建
   home_preference: 偏好设置   # 覆盖框架自带的键也可以

规则：

- 首行是语言显示名（``#`` 加名字）；文件名（``zh_CN.yaml`` ）是语言代码。
- 合并顺序：框架、插件、``locale_dirs`` ，同名键后者覆盖，所以站点可以改写框架文案。
- 新语言会被自动加入语言列表（框架内置 ``/lang/{code}`` 路由用于切换）。
- 前端另有一套 ``vj4/ui/static/locale/*.js`` （由框架 ``vj4/locale/*.yaml`` 经 gulp
  生成），供 JS 使用；应用插件暂不参与该产物。

静态资源
--------

``static_dirs`` 的第一个目录挂在 ``/app-static/`` ，其余挂在 ``/app-static/<name>/`` ；
模板里用 ``app_static_url('app.css')`` 引用。

.. warning::

   ``/app-static/`` 能被正确匹配，依赖框架把兜底路由 ``/`` 最后注册。若你在别处
   自行调用 ``router.add_static`` ，也要保持「更具体的前缀先注册」。

前端构建
--------

框架的前端产物（``vj4/.uibuild`` ）只包含框架自己的 CSS 与 JS，不会扫描你的项目。
应用有两种选择：

方式 A：纯 CSS（零构建）
   把 CSS 放进 ``static_dirs`` 目录，模板里写
   ``<link rel="stylesheet" href="{{ app_static_url('app.css') }}">`` 。

方式 B：Stylus（自建 webpack）
   要点：

   - ``resolve.alias = { vj: '<vj4 包内>/ui' }`` ，与框架一致，``~vj/...`` 通用；
   - ``stylus-loader`` 的 ``import`` 注入 ``common/globals.inc.styl`` （框架的变量与
     函数层，不含 iconfont 等构建产物），即可使用 ``$primary-color`` 等；
   - ``output.path`` 指向应用的静态目录，产物用 ``app_static_url`` 引用。

   完整可运行的例子见 ``examples/example_site/frontend/`` 。

.. note::

   框架内部还有 ``~vj/misc/.iconfont/*`` 这类只在框架自身构建里成立的别名（指向
   gulp 生成的 iconfont 产物）。这也是外部工程应当注入 ``globals.inc.styl`` 而非
   完整 ``common.inc.styl`` 的原因。

页面级 JS
---------

框架的页面对象机制（``vj4/ui/pages/*.page.js`` 里的 ``NamedPage('route_name', ...)`` ）
只在框架自身的 webpack 上下文里发现文件，应用目录不会被扫描。因此：

- 页面脚本请写在应用静态目录，用 ``<script>`` 加 ``app_static_url`` 引入；
- 确实需要页面对象时，须自建 webpack 并把 ``context`` 与 ``resolve.alias`` 指向
  已安装的 ``vj4/ui`` （进阶用法）。
