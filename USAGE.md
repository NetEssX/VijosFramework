# VijosFramework（vjf）使用文档

本文面向**用 VijosFramework（vjf）搭建站点**的开发者，从安装、建站、写路由，到模板、模型、插件、
登录与部署，给出一条能跑通的路径。框架内部设计说明见 [`docs/`](docs/)。

- 适用版本：4.0.3
- 技术栈：Python 3.8+、aiohttp 3.7、Jinja2、MongoDB；RabbitMQ 与 SMTP 可选
- 示例：[`examples/minimal_site`](examples/minimal_site)（无数据库）与
  [`examples/example_site`](examples/example_site)（完整功能）

---

## 0. 先选一种建站模式

VijosFramework 同时支持两种用法，选择错误会直接导致 404、模板报错或登录不可用。

### 模式 A：完整站点（推荐）

保留框架内置页面（`/`、`/login`、`/user/{uid}`、`/admin` 等），自己新增路由：

```python
vj4app.create_app(
    handlers=['my_site.handlers'],
    models=['my_site.models'],
    template_dirs=['my_site/templates'],
    static_dirs=['my_site/static'],
    site_name='My Site',
    url_prefix='https://my-site.example.com',
    oauth_client_id='...',
    oauth_client_secret='...',
)
```

特点：需要 MongoDB；有会话、用户、权限、CSRF、OAuth 登录；页面可继承
`layout/basic.html`。

### 模式 B：独立站点（无数据库）

只使用框架的请求/模板/静态资源能力，不要内置页面：

```python
vj4app.create_app(
    handlers=['my_site.handlers'],
    template_dirs=['my_site/templates'],
    site_name='My Site',
    use_db=False,
    use_mq=False,
    include_framework_handlers=False,
)
```

特点：不需要 MongoDB/RabbitMQ；没有登录与权限，每个请求都是匿名访客；
页面应继承 `layout/simple.html`（`layout/basic.html` 会引用 `home_main`、
`user_login` 等内置路由，独立模式下这些路由不存在）。

> 本文第 2 节先给一个**模式 B** 的完整可运行例子，第 3 节再说明模式 A。

---

## 1. 安装与构建

### 1.1 安装

从 PyPI 安装（分发包名 `vjf`，完整名 VijosFramework）：

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install vjf
```

从源码安装：

```bash
git clone <repo-url> VijosFramework
cd VijosFramework

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements.txt
pip install -e .
```

> 分发包名为 `vjf`，Python 导入包名仍为 `vj4`（兼容已有代码）；命令行入口为
> `vjf-server`，并保留 `vj4-server` 别名。

### 1.2 构建前端资源

框架的 CSS/JS 由 `vj4/ui` 经 webpack 构建到 `vj4/.uibuild/`：

```bash
yarn
yarn build              # 开发构建
yarn build:production   # 生产构建（文件名带 hash）
```

`.uibuild/` 不在版本库中。如果只拿到源码、没有执行构建，页面仍可能渲染，但
`static_url('vj4.css')` 等资源会 404。使用官方 wheel 时静态资源已随包安装，
应用侧不需要 Node/Yarn。

### 1.3 启动数据库（模式 A）

```bash
docker run -d --name mongo44 -p 127.0.0.1:27017:27017 mongo:4.4
```

RabbitMQ 只在需要跨进程实时推送时使用；不启动时框架会在启动日志中给出警告，
进程内事件仍然可用。

### 1.4 环境要求速查

| 组件 | 是否必需 | 说明 |
|---|---|---|
| Python 3.8+ | 必需 | 框架与示例均按 3.8 语法编写 |
| MongoDB 3.0+ | 模式 A 必需 | 用户、会话、权限、模型数据 |
| Node.js 10+ / Yarn | 仅构建框架前端 | 用 wheel 时不需要 |
| RabbitMQ | 可选 | 跨进程 `bus` 广播、站内信实时推送 |
| SMTP | 可选 | 发送验证/通知邮件 |

---

## 2. 第一个站点（独立模式，5 分钟）

下面创建一个不依赖数据库的站点，最终访问 `http://127.0.0.1:8080/`。

### 2.1 目录结构

```text
my_site/
├── __init__.py
├── __main__.py
├── handlers.py
└── templates/
    └── my_home.html
```

在项目根目录（与 `my_site/` 同级）执行后续命令。

### 2.2 `my_site/__init__.py`

```python
"""My first vj4 site."""
```

### 2.3 `my_site/handlers.py`

```python
from vj4 import app
from vj4.handler import base


@app.route('/', 'my_home')
class MyHomeHandler(base.Handler):
    async def get(self):
        self.render('my_home.html', message='Hello, vj4!')


@app.route('/hello/{name}', 'my_hello')
class MyHelloHandler(base.Handler):
    @base.route_argument
    @base.sanitize
    async def get(self, *, name: str):
        self.render('my_home.html', message='Hello, {0}!'.format(name))
```

要点：

- `@app.route(url, name)` 在**导入模块时**注册路由；`name` 用于
  `reverse_url(name, **params)`。
- `base.Handler` 的 `get`/`post` 是协程；`self.render(...)` 渲染模板。
- `@base.route_argument` 把 `{name}` 路径参数注入方法参数。
- `@base.sanitize` 按类型注解转换并丢弃未声明字段（`name: str`）。

### 2.4 `my_site/templates/my_home.html`

```html
{% extends "layout/simple.html" %}
{% block body %}
<div class="main">
  <div class="section">
    <div class="section__header">
      <h1 class="section__title">My Site</h1>
    </div>
    <div class="section__body typo">
      <p>{{ message }}</p>
      <p>当前路径：<code>{{ handler.url }}</code></p>
      <p><a href="{{ static_url('vj4.css') }}">框架样式表</a></p>
    </div>
  </div>
</div>
{% endblock %}
```

`layout/simple.html` 只提供 HTML 外壳与 `<head>`，不包含导航栏，适合
`include_framework_handlers=False` 的站点。

### 2.5 `my_site/__main__.py`

```python
from os import path

from aiohttp import web

from vj4 import app as vj4app

HERE = path.dirname(__file__)


def main():
    application = vj4app.create_app(
        handlers=['my_site.handlers'],
        template_dirs=[path.join(HERE, 'templates')],
        site_name='My Site',
        url_prefix='http://127.0.0.1:8080',
        use_db=False,
        use_mq=False,
        include_framework_handlers=False,
    )
    web.run_app(application, host='127.0.0.1', port=8080)


if __name__ == '__main__':
    main()
```

### 2.6 运行

```bash
python -m my_site
```

访问：

- <http://127.0.0.1:8080/> → `Hello, vj4!`
- <http://127.0.0.1:8080/hello/Ada> → `Hello, Ada!`

如果 `static_url('vj4.css')` 返回 404，说明还没有执行 `yarn build`，见 1.2。

---

## 3. 完整站点与 `create_app`

### 3.1 一个完整的工厂调用

```python
from aiohttp import web
from vj4 import app as vj4app
from vj4.plugins import messages


def main():
    application = vj4app.create_app(
        # 自己的路由与模型：点分模块路径，导入即注册。
        handlers=['my_site.handlers'],
        models=['my_site.models'],

        # 模板、静态资源、翻译。可给多个目录。
        template_dirs=['my_site/templates'],
        static_dirs=['my_site/static'],
        locale_dirs=['my_site/locale'],

        # 可选功能插件；站内信需要数据库。
        plugins=[messages],

        # 品牌与站点地址。
        site_name='My Site',
        site_url='https://my-site.example.com',
        logo_url='https://my-site.example.com/static/logo.png',
        url_prefix='https://my-site.example.com',

        # MongoDB。
        db_host='127.0.0.1',
        db_port=27017,
        db_name='my_site',

        # OAuth 登录（不需要登录可省略）。
        oauth_client_id='oauth_xxxxxxxx',
        oauth_client_secret='xxxxxxxx',
        oauth_auth_base='https://accounts.netessx.com',
    )
    web.run_app(application, host='0.0.0.0', port=8080)


if __name__ == '__main__':
    main()
```

### 3.2 参数速查

| 参数 | 类型 | 说明 |
|---|---|---|
| `plugins` | 模块列表 | 已导入的插件模块，可带模板/静态/翻译/索引 |
| `handlers` | 字符串列表 | 点分模块路径，导入以执行 `@app.route` |
| `models` | 字符串/模块列表 | 启动时调用其 `ensure_indexes()` |
| `template_dirs` | 路径列表 | 框架模板之后、插件模板之前搜索 |
| `static_dirs` | 路径列表 | 第一个挂 `/app-static/`，其余挂 `/app-static/<name或序号>/` |
| `locale_dirs` | 路径列表 | `<lang>.yaml`，最后加载，可覆盖框架与插件文案 |
| `include_framework_handlers` | bool | 是否注册框架内置页面，默认 `True` |
| `override_framework_templates` | bool | 让 `template_dirs` 优先于框架模板，默认 `False` |
| `**option_overrides` | 任意 | 其余配置项，见 3.3 |

`create_app` 会在构造应用**之前**应用配置覆盖，因此 `debug`、`static`、
`sentry_dsn` 等启动期选项必须在调用时传入。未定义的选项名会在构造后抛出：

```text
ValueError: Unknown option(s): my_typo
```

### 3.3 常用配置项

| 选项 | 默认 | 说明 |
|---|---|---|
| `debug` | `True` | 模板自动重载、错误细节 |
| `static` | `True` | 是否由应用提供静态文件 |
| `use_db` | `True` | 是否连接 MongoDB；`False` 时无会话/用户/模型 |
| `use_mq` | `True` | 是否尝试连接 RabbitMQ；失败只警告 |
| `url_prefix` | `https://accounts.netessx.com` | 站点根 URL，邮件链接与 OAuth 回调依赖它 |
| `cdn_prefix` | `/` | 静态资源前缀，可指向 CDN |
| `ip_header` | `''` | 反向代理下取真实 IP 的请求头，如 `X-Forwarded-For` |
| `cookie_secure` | `False` | HTTPS 站点应设为 `True` |
| `cookie_domain` | `''` | Cookie 作用域 |
| `unsaved_session_expire_seconds` | `43200` | 未勾选“记住我”的会话有效期 |
| `saved_session_expire_seconds` | `2592000` | 勾选“记住我”的会话有效期 |
| `site_name` / `site_url` / `logo_url` | 见选项定义 | 品牌信息 |
| `default_avatar` | `''` | 无头像用户兜底头像 |
| `footer_htmls` | `''` | 页脚附加 HTML，按行分隔 |
| `sentry_dsn` | `''` | 设置后启用 Sentry 中间件 |
| `db_host` / `db_port` / `db_name` | `localhost` / `27017` / `vj4` | MongoDB 连接 |
| `db_username` / `db_password` / `db_auth_source` | `''` | MongoDB 认证 |
| `mq_host` / `mq_vhost` | `localhost` / `/` | RabbitMQ 连接 |
| `oauth_client_id` / `oauth_client_secret` | `''` | OAuth 应用凭据 |
| `oauth_auth_base` | `https://accounts.netessx.com` | 认证服务器根地址 |
| `oauth_redirect_uri` | `''` | 覆盖默认回调地址 |
| `oauth_scope` | `user:profile user:email` | 申请的 scope |
| `smtp_host` / `smtp_port` / `smtp_user` / `smtp_password` | `''` / `465` / `''` / `''` | 邮件 |
| `mail_from` | `''` | 发件人 |

所有选项也可以写成命令行参数，例如：

```bash
python -m vj4.server --db-host=127.0.0.1 --db-name=my_site --no-debug
```

布尔选项使用 `--flag` / `--no-flag`。

### 3.4 路由冲突与首页

- 默认 `include_framework_handlers=True` 时，框架已经占用了 `/`、`/login` 等
  路径；自定义路由应使用其他路径（如 `/hello`），否则 aiohttp 会报重复路由。
- 想替换首页，推荐保留框架 handler，设置 `override_framework_templates=True`，
  并在 `template_dirs` 中放置同名 `home.html`。
- 想完全接管站点，设置 `include_framework_handlers=False`，并像第 2 节那样使用
  `layout/simple.html` 或自己的基础模板。

---

## 4. Handler：路由、表单与错误

### 4.1 基本 Handler

```python
from vj4 import app
from vj4.handler import base


@app.route('/hello', 'hello')
class HelloHandler(base.Handler):
    async def get(self):
        self.render('hello.html')

    async def post(self):
        self.json({'ok': True})
```

`base.Handler` 是 `aiohttp.web.View` 与 `HandlerBase` 的组合，`prepare()` 会自动：

- 从 cookie 恢复会话、加载当前用户；
- 检查封禁状态（被封禁用户 302 到 `/banned`，`/login`、`/logout`、`/banned` 豁免）；
- 准备 `self.view_lang`、`self.timezone`、`self.csrf_token`。

常用成员：

| 成员 | 说明 |
|---|---|
| `self.user` | 当前用户文档；未登录为 `builtin.USER_GUEST` |
| `self.session` | 当前会话字典 |
| `self.has_priv(priv)` / `self.check_priv(priv)` | 权限判断 / 不满足抛 `PrivilegeError` |
| `self.remote_ip` | 客户端 IP（受 `ip_header` 影响） |
| `self.csrf_token` | 当前会话的 CSRF token；无会话时为空串 |
| `self.reverse_url(name, **params)` | 生成 URL |
| `self.redirect(url)` | 302 |
| `self.json(obj)` / `self.render(template, **ctx)` | 返回 JSON / HTML |
| `self.json_or_render(...)` / `self.json_or_redirect(...)` | 根据 `Accept` 协商 |
| `self.prefer_json` | 请求是否更偏好 JSON |

### 4.2 路径、查询与表单参数

推荐用装饰器组合，顺序为**从外到内**：

```python
@app.route('/notes', 'notes')
class NotesHandler(base.Handler):
    @base.get_argument          # 1. 把 query 合入 kwargs
    @base.sanitize              # 2. 按注解转换，丢弃未声明字段
    async def get(self, *, page: int = 1):
        self.render('notes.html', page=page)
```

```python
@app.route('/note/{note_id}', 'note')
class NoteHandler(base.Handler):
    @base.route_argument        # 1. 把 match_info 合入 kwargs
    @base.sanitize
    async def get(self, *, note_id: str):
        ...
```

普通 POST（不经过 `OperationHandler`）：

```python
@app.route('/preview', 'preview')
class PreviewHandler(base.Handler):
    @base.post_argument         # 1. 先解析 body
    @base.require_csrf_token    # 2. 校验隐藏字段 csrf_token
    @base.sanitize              # 3. 类型转换
    async def post(self, *, text: str):
        self.json({'html': str(misc.markdown(text))})
```

> 顺序很重要：如果 `require_csrf_token` 在 `post_argument` 外层，此时表单还没
> 解析，必然拿不到 `csrf_token`。

`sanitize` 支持的注解包括 `str`、`int`、`bool` 等。`bool` 接受
`1/true/yes/on` 与 `0/false/no/off`（大小写不敏感）；无法转换时抛出
`InvalidArgumentError`，由框架渲染为错误页/JSON。

### 4.3 `OperationHandler`：一个 URL 多个操作

表单里用隐藏字段 `operation` 选择方法：

```python
from vj4 import app, error
from vj4.handler import base
from vj4.model import builtin
from my_site import models


@app.route('/notes/new', 'notes_new')
class NotesNewHandler(base.OperationHandler):
    @base.require_priv(builtin.PRIV_USER_PROFILE)
    @base.require_csrf_token
    @base.sanitize
    async def post_create(self, *, title: str, content: str = ''):
        if not title.strip():
            raise error.ValidationError('title')
        await models.add(title=title, content=content, owner_uid=self.user['_id'])
        self.json_or_redirect(self.reverse_url('notes'))

    @base.require_priv(builtin.PRIV_USER_PROFILE)
    @base.require_csrf_token
    async def post_delete(self, *, id: str):
        ...
```

对应 HTML：

```html
<form method="post" action="{{ reverse_url('notes_new') }}">
  <input type="hidden" name="csrf_token" value="{{ handler.csrf_token }}">
  <input type="hidden" name="operation" value="create">
  <input name="title" type="text" required>
  <textarea name="content"></textarea>
  <button type="submit">Create</button>
</form>
```

`OperationHandler.post` 会：

1. 解析表单；
2. 取出 `operation`（缺省为 `default`）；
3. 调用 `post_<operation>(**其余字段)`；
4. 方法不存在时抛 `InvalidOperationError`。

### 4.4 错误处理

业务错误直接抛框架异常，`Handler.__await__` 会统一渲染：

```python
from vj4 import error

raise error.ValidationError('title')
raise error.PrivilegeError(builtin.PRIV_ADMIN)
raise error.UserNotFoundError(uid)
raise error.UserFacingError('OAuth is not configured.')
```

- `UserFacingError` 子类：渲染 `error.html`（或 JSON，取决于 `Accept`），
  并记录 warning 日志。
- 其他异常：记录 error 日志并交给 aiohttp 返回 500。
- `NeedRedirect` 会被转为 302（封禁闸门即使用它）。

JSON 客户端可发送 `Accept: application/json`，错误会变成
`{"error": {"message": ..., ...}}`。

### 4.5 WebSocket / SockJS

```python
from vj4 import app
from vj4.handler import base
from vj4.service import event


@app.connection_route('/demo/ws', 'demo_ws')
class DemoConnection(base.Connection):
    async def on_open(self):
        await super(DemoConnection, self).on_open()
        event.subscribe(self.on_note, ['demo-note'])

    async def on_note(self, e):
        self.send(type='note', data=e['value'])

    async def on_close(self):
        event.unsubscribe(self.on_note)
```

`connection_route(prefix, name)` 注册 SockJS 端点；客户端消息会 JSON 解码后传给
`on_message(**payload)`。`self.send(**kwargs)` 会 JSON 编码。

---

## 5. 模板

### 5.1 继承关系

| 模板 | 适用场景 | 覆盖块 |
|---|---|---|
| `layout/html5.html` | 只要 HTML 外壳 | `body` |
| `layout/simple.html` | 独立站点，无导航 | `body` |
| `layout/basic.html` | 完整站点，含导航/页脚 | `content` |

完整站点示例：

```html
{% extends "layout/basic.html" %}
{% block content %}
<div class="section">
  <div class="section__header">
    <h1 class="section__title">{{ _('Notes') }}</h1>
  </div>
  <div class="section__body typo">
    {{ note['content']|markdown }}
  </div>
</div>
{% endblock %}
```

### 5.2 自动注入的上下文

`self.render(template, **kwargs)` 会自动加入：

| 名称 | 说明 |
|---|---|
| `handler` | 当前 Handler 实例（`handler.user`、`handler.csrf_token` 等） |
| `_` | 翻译函数 |
| `page_name` / `page_title` | 当前路由名 / 标题 |
| `path_components` | 面包屑 |
| `reverse_url` | 生成 URL |
| `datetime_span` | 格式化时间并带 `data-timestamp` |
| `static_url(name)` | 框架静态资源（走 `.uibuild` manifest） |
| `app_static_url(name)` | 应用静态资源（`/app-static/...`） |
| `paginate` | 分页页码计算 |
| `plugin_enabled(name)` | 插件是否启用 |
| `nav_items()` | 导航项 |

> 模板里写 CSRF 字段时用 `{{ handler.csrf_token }}`，不是 `{{ csrf_token }}`。

### 5.3 过滤器

| 过滤器 | 示例 |
|---|---|
| `markdown` | `{{ text|markdown }}`，白名单清洗，保留 TeX |
| `nl2br` | `{{ text|nl2br }}` |
| `json` | `{{ obj|json }}` |
| `gravatar_url` | `{{ email|gravatar_url }}` |
| `format_size` | `{{ 12345678|format_size }}` |
| `format_seconds` | `{{ 3725|format_seconds }}` |
| `base64_encode` | `{{ value|base64_encode }}` |
| `isdigit` | `{{ value|isdigit }}` |

### 5.4 静态资源

```html
<link rel="stylesheet" href="{{ static_url('vj4.css') }}">
<script src="{{ app_static_url('app.js') }}"></script>
```

- `static_url` 读取 `vj4/.uibuild/static-manifest.json`，构建后文件名带 hash。
- `app_static_url` 固定拼 `/app-static/`。
- `cdn_prefix` 可整体指向 CDN。

### 5.5 翻译

在 `locale/` 放 `<lang>.yaml`，第一行是语言显示名注释，其余是“英文原文: 译文”：

```yaml
#简体中文
'Hello': 你好
'Notes': 笔记
```

通过 `create_app(locale_dirs=[...])` 加载，或在插件里声明 `LOCALE_DIR`。
同 key 后加载的目录覆盖先加载的（应用目录最后加载）。

---

## 6. 模型与数据库

### 6.1 定义模型

```python
import datetime

from vj4 import db
from vj4.util import argmethod


def get_multi(**kwargs):
    return db.coll('note').find(kwargs)


@argmethod.wrap
async def add(title: str, content: str, owner_uid: int):
    doc = {
        'title': title,
        'content': content,
        'owner_uid': owner_uid,
        'create_at': datetime.datetime.utcnow(),
    }
    result = await db.coll('note').insert_one(doc)
    doc['_id'] = result.inserted_id
    return doc


async def ensure_indexes():
    await db.coll('note').create_index('owner_uid')
    await db.coll('note').create_index([('create_at', -1)])
```

启动时把模块传给工厂：

```python
create_app(models=['my_site.models'], ...)
```

框架会导入该模块并 `await ensure_indexes()`；插件也可以在自己的
`ensure_indexes()` 里建索引。

注意：

- `db.coll()` 必须在应用初始化之后调用；模块导入时不要直接建 collection 连接。
- `create_app(...)` 默认 `use_db=True`；模式 B 下调用 `db.coll()` 会抛
  `RuntimeError`。
- `@argmethod.wrap` 只在模块以 `__main__` 运行时注册 CLI：

```python
if __name__ == '__main__':
    argmethod.invoke_by_args()
```

然后可以：

```bash
python -m my_site.models add --title=hello --content=world --owner_uid=1
```

### 6.2 分页

```python
from vj4.util import pagination

cursor = models.get_multi().sort([('create_at', -1)])
docs, num_pages, count = await pagination.paginate(cursor, page, 10)
self.json_or_render('notes.html', notes=docs, page=page,
                    num_pages=num_pages, count=count)
```

`paginate` 会校验 `page > 0`，并并发执行 `count()` 与 `skip/limit/to_list()`。
模板里可导入 `components/paginator.html`：

```html
{% import "components/paginator.html" as paginator with context %}
{{ paginator.render(page, num_pages) }}
```

---

## 7. 插件、导航与覆盖内置页面

### 7.1 插件契约

插件就是**一个已导入的模块**，可选声明：

```python
# my_plugin/__init__.py
from os import path

from my_plugin import handlers as _handlers  # noqa: F401  导入即注册路由
from my_plugin import model as _model

NAME = 'my_plugin'
TEMPLATES_DIR = path.join(path.dirname(__file__), 'templates')
STATIC_DIR = path.join(path.dirname(__file__), 'static')
LOCALE_DIR = path.join(path.dirname(__file__), 'locale')


async def ensure_indexes():
    await _model.ensure_indexes()
```

启用：

```python
from my_plugin import ...
create_app(plugins=[my_plugin], ...)
```

规则：

- `NAME` 用于 `plugin_enabled('my_plugin')` 和静态资源子路径。
- 应用 `static_dirs` 的第一个目录挂 `/app-static/`；没有应用目录时，第一个声明
  `STATIC_DIR` 的插件挂该前缀；其余目录挂 `/app-static/<NAME>/` 或
  `/app-static/<序号>/`。`app_static_url('x.js')` 只能拼第一个前缀，其余目录
  请在模板里手写完整前缀。
- 模板搜索顺序固定为：框架模板 → 应用 `template_dirs` → 插件模板。
  `override_framework_templates=True` 只会把应用目录移到框架模板之前，插件仍在
  最后。因此插件不能覆盖框架内置模板；要替换内置页面，请用应用目录 +
  `override_framework_templates=True`。
- 站内信是可选插件：

```python
from vj4.plugins import messages
create_app(plugins=[messages], ...)
```

模板入口用 `{% if plugin_enabled('messages') %}` 控制。

### 7.2 导航栏

在模块导入时注册：

```python
from vj4 import app

app.register_nav_item('notes', title='Notes', icon='comment',
                      priv=vj4.model.builtin.PRIV_USER_PROFILE,
                      group='main')
```

`partials/nav.html` 会自动读取 `nav_items()`，按 `group`（`main`/`secondary`）
和权限过滤。`route` 必须是已注册的路由名。

### 7.3 覆盖内置页面

保留内置路由，只替换模板：

```python
create_app(
    template_dirs=['my_site/templates'],
    override_framework_templates=True,
    ...
)
```

然后放置 `my_site/templates/home.html`、`partials/nav.html` 等同名文件即可。
不开启该选项时，框架模板优先，同名文件不会生效。

---

## 8. 登录、用户与权限

### 8.1 OAuth 登录流程

1. `GET /login`：生成 `state` 写入会话，302 到认证服务器；
2. 用户在认证服务器授权；
3. 回调 `GET /oauth/callback?code=...&state=...`；
4. 框架校验 `state`，用 `code` 换 access token，再读 `/api/user/me`；
5. 按 `oauth_uid` 查本地用户：存在则登录；不存在则创建；
6. 建立会话并跳回首页。

框架**不包含注册与密码登录**。用户必须来自 OAuth 认证服务器。

### 8.2 配置

```python
create_app(
    url_prefix='https://my-site.example.com',
    oauth_client_id='oauth_xxxxxxxx',
    oauth_client_secret='xxxxxxxx',
    oauth_auth_base='https://accounts.netessx.com',
    # oauth_redirect_uri='https://my-site.example.com/oauth/callback',
    # oauth_scope='user:profile user:email',
)
```

- `url_prefix` 必须是外部可访问的站点根 URL，默认回调地址由它推导为
  `<url_prefix>/oauth/callback`。
- 认证服务器登记的 Redirect URI 必须与之一致，或用 `oauth_redirect_uri` 覆盖。
- 需要 `use_db=True`（会话与用户都存 MongoDB）。

### 8.3 首次创建管理员

```bash
python -m vj4.model.user add -1 admin dummy@example.com
python -m vj4.model.user set_superadmin -1
```

然后让该邮箱通过 OAuth 登录；首次登录会按用户名认领这个本地账号并写入
`oauth_uid`。

### 8.4 会话与 CSRF

- 浏览器持有 `sid`（可选 `save`）cookie；会话数据在 `token` 集合。
- 修改会话必须 `await self.update_session(**kwargs)`；直接改 `self.session`
  不会持久化。
- 所有会改变状态的表单都应带 `csrf_token` 并加 `@base.require_csrf_token`。
- 登出后 session 删除，cookie 清除。

### 8.5 权限位

常用权限见 `vj4.model.builtin`：

| 权限 | 含义 |
|---|---|
| `PRIV_USER_PROFILE` | 已登录用户（默认权限） |
| `PRIV_ADMIN` | 管理后台 |
| `PRIV_SET_PRIV` | 修改他人权限 |
| `PRIV_VIEW_USER_SECRET` | 查看他人私密资料 |
| `PRIV_USER_SET_BAN` | 封禁/解封 |
| `PRIV_USER_SET_TITLES` | 设置用户称号 |

CLI：

```bash
python -m vj4.model.user set_priv <uid> <int>
python -m vj4.model.user set_superadmin <uid>
```

---

## 9. 服务层

### 9.1 事件：进程内 vs 跨进程

```python
from vj4.service import event, bus

# 进程内：所有 worker 各自收到自己进程里发布的事件。
await event.publish('note-created', {'id': note_id})

# 跨进程：需要 RabbitMQ；broker 不可用时会抛异常，建议捕获。
try:
    await bus.publish('note-created', {'id': note_id})
except Exception:
    pass
```

订阅：

```python
event.subscribe(callback, ['note-created'])
bus.subscribe(callback, ['note-created'])
```

回调是协程，参数为 `{'key': ..., 'value': ...}`。

### 9.2 小对象缓存

```python
from vj4.service import smallcache

smallcache.set_local('stats', {'users': 42})
value = smallcache.get('stats', {})       # 深拷贝
await smallcache.unset_global('stats')     # 通过 bus 通知其他进程
```

容量由 `smallcache_max_entries` 控制（默认 64，LRU）。

### 9.3 邮件

```python
await self.send_mail(
    'user@example.com',
    'Welcome',
    'mail/welcome.html',   # 放在 my_site/templates/mail/welcome.html
    user=self.user,
)
```

需要在工厂里配置：

```python
create_app(
    smtp_host='smtp.example.com',
    smtp_port=465,
    smtp_user='...',
    smtp_password='...',
    smtp_use_tls=True,       # 465 隐式 TLS；当前实现 False 表示不启用 TLS
    mail_from='noreply@example.com',
)
```

发送失败抛 `SendMailError`。邮件模板同样走 Jinja 环境。

### 9.4 静态资源清单

`static_url` 依赖 `vj4/.uibuild/static-manifest.json`。构建后请把
`.uibuild` 下的文件与 manifest 一起发布；直接 `pip install git+...` 源码不会
带这些产物，应使用 wheel。

---

## 10. 运行、部署与命令行

### 10.1 开发运行

框架自带站点：

```bash
python -m vj4.server --debug --db-host=127.0.0.1 --db-port=27017
```

默认监听 `http://127.0.0.1:8888`。

自定义站点：

```bash
python -m my_site
```

### 10.2 生产运行

```bash
python -m vj4.server \
  --listen=http://0.0.0.0:8888 \
  --prefork=4 \
  --no-debug \
  --db-host=127.0.0.1 \
  --db-name=my_site
```

或使用安装后的入口：

```bash
vj4-server --listen=http://0.0.0.0:8888 --prefork=4
```

`prefork` 会在创建应用之前 fork 子进程，每个子进程独立建立数据库连接。

### 10.3 Nginx 反向代理示例

```nginx
server {
    listen 443 ssl;
    server_name my-site.example.com;

    location / {
        proxy_pass http://127.0.0.1:8888;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

对应应用配置：

```python
create_app(
    ip_header='X-Forwarded-For',
    cookie_secure=True,
    url_prefix='https://my-site.example.com',
    ...
)
```

### 10.4 静态资源与 CDN

- 自托管：确保 `vj4/.uibuild` 存在，或让 Nginx 直接服务它。
- CDN：`create_app(cdn_prefix='https://cdn.example.com/')`，并把 `.uibuild`
  内容同步到 CDN。

---

## 11. 测试与常见问题

### 11.1 离线测试

不依赖 MongoDB/RabbitMQ 的回归测试：

```bash
python -m unittest \
  vj4.test.test_app \
  vj4.test.test_misc \
  vj4.test.test_pwhash \
  vj4.test.test_validator \
  vj4.test.test_smallcache.OfflineTest -v
```

`vj4.test.test_model` 是模型层集成测试，需要本地 MongoDB 与 RabbitMQ（CI 使用
服务容器）。为自己的站点写测试时，可以用 `aiohttp.test_utils.TestServer` +
`TestClient`，并以 `use_db=False, use_mq=False` 启动应用。

### 11.2 常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| `RuntimeError: Database is not initialized` | `use_db=False` 或应用尚未初始化就调用 `db.coll()` | 用完整模式并先 `create_app`；模式 B 不要访问模型 |
| `/login` 返回 500，日志 `OAuth is not configured` | 未配置 `oauth_client_id/secret` | 配置 OAuth，或不要暴露登录入口 |
| `/oauth/callback` 报 `ValidationError('state')` | 会话丢失、回调地址跨域、state 被复用 | 检查 cookie/`url_prefix`/回调 URI；重新从 `/login` 发起 |
| 表单提交报 `CsrfTokenError` | 缺少 `csrf_token` 或会话已过期 | 模板加隐藏字段，重新登录 |
| `InvalidOperationError` | 表单缺少 `operation` 或方法名拼错 | 加 `<input name="operation" value="create">`，方法名 `post_create` |
| `TemplateNotFound` | `template_dirs` 路径不对，或模板名拼错 | 用绝对路径；确认目录下有该文件 |
| 页面没有样式，`vj4.css` 404 | 未构建 `.uibuild` | `yarn build`，或使用带资源的 wheel |
| `ValueError: Unknown option(s)` | `create_app` 传了未定义选项 | 检查拼写；只传本文/`docs/application.rst` 中的选项 |
| `layout/basic.html` 渲染报 `KeyError: 'home_main'` | 独立模式关闭了框架 handler | 改用 `layout/simple.html`，或保留内置 handler |
| 静态资源 404（`/app-static/...`） | `static_dirs` 未传/目录不存在 | 传 `static_dirs` 并确认文件存在 |
| 站内信没有实时更新 | 未启动 RabbitMQ 或未启用插件 | 启用 `plugins=[messages]`；跨进程需 broker |

### 11.3 调试建议

- 开发时保持 `debug=True`，模板修改会自动重载。
- 用 `logging` 查看 `User facing error by ...` 与 `System error by ...` 日志。
- 页面异常优先检查：路由名是否注册、模板是否在搜索路径、是否误用了
  `layout/basic.html`。
- 需要看请求细节时，可在 handler 里临时 `self.json({...})` 返回上下文。

---

## 12. 进一步阅读

- [`examples/README.md`](examples/README.md)：两个示例站的逐页说明
- [`docs/getting-started.rst`](docs/getting-started.rst)：快速开始（Sphinx）
- [`docs/application.rst`](docs/application.rst)：`create_app` 与全部配置
- [`docs/handlers.rst`](docs/handlers.rst)：Handler/装饰器细节
- [`docs/templates.rst`](docs/templates.rst)：模板与前端资源
- [`docs/plugins.rst`](docs/plugins.rst)：插件契约
- [`docs/auth.rst`](docs/auth.rst)：OAuth 与用户模型
- [`docs/services.rst`](docs/services.rst)：事件、缓存、邮件
- [`docs/deployment.rst`](docs/deployment.rst)：部署与打包

如果文档与代码不一致，以 `vj4/` 下的实现为准；欢迎提 issue 或直接改
`USAGE.md`。
