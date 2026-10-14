# 使用文档

`vj4` 是一个基于 aiohttp + Jinja2 + MongoDB 的建站框架。它自带一套基础用户系统
（会话、权限、OAuth 登录）、服务层（邮件、缓存、事件总线）和前端资源，你只需
注册自己的 handler / 模板 / 模型即可建站。

## 安装

```bash
pip install -e .              # 从源码安装（推荐开发时使用）
# 或
python -m build && pip install dist/vj4-*.whl
```

依赖见 `requirements.txt`。注意 `aiomongo` 未发布到 PyPI，需从 git 安装。

## 快速开始

最小可运行站点：

```python
# my_site/__init__.py
from aiohttp import web
from vj4 import app as vj4app
from vj4.handler import base


@app.route('/hello', 'hello')
class HelloHandler(base.Handler):
    async def get(self):
        self.render('hello.html')


def main():
    app = vj4app.create_app(site_name='My Site')
    web.run_app(app, port=8080)
```

```html
<!-- my_site/templates/hello.html -->
{% extends "layout/basic.html" %}
{% block content %}
<div class="section"><div class="section__body typo">
  <h1>Hello</h1>
</div></div>
{% endblock %}
```

启动前需准备 MongoDB 与前端产物：

```bash
docker run -d -p 127.0.0.1:27017:27017 mongo:4.4
yarn build                       # 生成 vj4/.uibuild（框架 CSS/JS）
python -m my_site
```

完整可运行示例见 [`examples/example_site`](../examples/README.md)。

## 不连接数据库 / 消息队列

简单站点可以把 MongoDB 与 RabbitMQ 都关掉：

```python
app = vj4app.create_app(
    app_modules=['my_site.handlers'],
    use_db=False,                     # 不连接 MongoDB
    use_mq=False,                     # 不连接消息队列
    include_framework_handlers=False, # 只注册本应用的 handler（可选）
)
```

- `use_db=False`：跳过 MongoDB 连接与建索引。此时**会话、用户、权限、模型均不可用**，
  每个请求都按匿名访客处理（`handler.base` 会走无数据库分支）；直接调用
  `db.coll(...)` 会抛 `RuntimeError`。适合纯展示/静态站点。
- `use_mq=False`：完全不尝试连接 broker。`vj4.service.event`（进程内事件）仍可用，
  跨进程的 `bus` 不可用。
- `include_framework_handlers=False`：不注册框架内置页面（首页、登录、设置等），
  只保留你自己注册的路由 —— 这样应用可以占用 `/`。

最小可运行示例见 [`examples/minimal_site`](../examples/minimal_site)（默认 8081 端口，
无需 Mongo 与 RabbitMQ）。

## 配置

配置通过 `create_app(**option_overrides)` 传入，必须在构造应用时给出（部分
选项在初始化阶段即被读取）。其余选项也可在模块内用
`options.define('name', default=..., help=...)` 声明。

### 框架核心

| 选项 | 默认 | 说明 |
|---|---|---|
| `debug` | `True` | 调试模式（模板自动重载、错误细节） |
| `static` | `True` | 是否由应用自身提供静态文件 |
| `listen` | `http://127.0.0.1:8888` | 监听地址（`vj4.server` 使用） |
| `prefork` | `1` | 工作进程数 |
| `url_prefix` | `https://accounts.netessx.com` | 站点根 URL，用于邮件链接与 OAuth 回调 |
| `cdn_prefix` | `/` | 静态资源前缀 |
| `ip_header` | `''` | 从哪个请求头取真实 IP（反向代理场景） |
| `unsaved_session_expire_seconds` | `43200` | 未勾选「记住我」的会话有效期 |
| `saved_session_expire_seconds` | `2592000` | 勾选「记住我」的会话有效期 |
| `cookie_domain` / `cookie_secure` | `''` / `False` | Cookie 作用域与 Secure 标记 |
| `lostpass_token_expire_seconds` | `3600` | 找回密码令牌有效期 |
| `sentry_dsn` | `''` | Sentry DSN，设置后启用 Sentry 中间件 |

### 品牌

| 选项 | 默认 | 说明 |
|---|---|---|
| `site_name` | `NetEssX` | 站点名，用于标题、面包屑、邮件主题 |
| `site_url` | `''` | 站点主页 URL（品牌链接） |
| `logo_url` | `''` | 站点 Logo URL |
| `github_url` | `''` | 源码仓库 URL |
| `footer_htmls` | `''` | 页脚附加 HTML，按行分隔 |
| `default_avatar` | `''` | 无头像用户的兜底头像 URL |

### OAuth 登录

| 选项 | 默认 | 说明 |
|---|---|---|
| `oauth_client_id` | `''` | 认证服务器签发的 Client ID |
| `oauth_client_secret` | `''` | 认证服务器签发的 Client Secret |
| `oauth_auth_base` | `https://accounts.netessx.com` | 认证服务器根 URL |
| `oauth_redirect_uri` | `''` | 覆盖回调地址（默认 `<url_prefix>/oauth/callback`） |
| `oauth_scope` | `user:profile user:email` | 申请的 scope，空格分隔 |

### 邮件

| 选项 | 默认 | 说明 |
|---|---|---|
| `smtp_host` / `smtp_port` | `''` / `465` | SMTP 服务器与端口 |
| `smtp_user` / `smtp_password` | `''` / `''` | SMTP 账号 |
| `smtp_use_tls` | `True` | 隐式 TLS(SMTPS)；置 `False` 用明文 + STARTTLS |
| `mail_from` | `''` | 发件人地址 |

### 数据库与消息队列

| 选项 | 默认 | 说明 |
|---|---|---|
| `use_db` | `True` | 是否连接 MongoDB；置 `False` 时无会话/用户/模型，站点变为无状态 |
| `db_host` / `db_port` / `db_name` | `localhost` / `27017` / `users` | MongoDB 连接 |
| `db_username` / `db_password` / `db_auth_source` | `''` | MongoDB 认证 |
| `use_mq` | `True` | 是否尝试连接消息队列 broker（不连接则仅进程内事件可用） |
| `mq_host` / `mq_vhost` | `localhost` / `/usermanagement` | RabbitMQ 连接 |

## 扩展方式

### 1. 注册路由

把模块路径传给 `create_app(app_modules=[...])`，模块内用 `@app.route` 声明：

```python
@app.route('/path/{arg}', 'route_name')
class MyHandler(base.Handler):
    @base.route_argument
    @base.sanitize
    async def get(self, *, arg: str):   # 注解用于类型转换与校验
        self.render('my.html')
```

WebSocket 用 `@app.connection_route(prefix, name)` 装饰 `base.Connection` 子类。

### 2. 添加模板

模板放在自己的目录，传给 `create_app(template_dirs=[...])`。搜索顺序是
**框架目录在前、应用目录在后**，因此应用可以新增模板，但不会覆盖同名框架模板。
应用模板用 `{% extends "layout/basic.html" %}` 复用框架布局。

页面 JS 与模板通过 `data-page`（等于路由名）关联，见「前端」一节。

### 3. 添加模型

模型模块暴露 `ensure_indexes()` 协程并在启动时自动建索引：

```python
# my_site/models.py
from vj4 import db


def get_multi(**kwargs):
    return db.coll('thing').find(kwargs)


async def ensure_indexes():
    await db.coll('thing').create_index('owner_uid')
```

```python
vj4app.create_app(model_modules=['my_site.models'])
```

### 4. 静态资源

`static_dirs` 的第一个目录挂在 `/app-static/`，其余挂在 `/app-static/<n>/`。
模板中用 `app_static_url('app.js')` 生成 URL。

## 认证与用户

框架不含注册与密码登录：用户通过外部 OAuth 认证服务器（NetEssX）登录。

流程：`GET /login` → 302 到认证服务器的 `/oauth/authorize` →
用户授权 → 回调 `GET /oauth/callback` → 服务端用 code 换 token →
读取 `/api/user/me` → 按 `oauth_uid` 建/查本地用户 → 建立会话。

- `GET /oauth/bind`：已登录用户把当前账号关联到某个 OAuth 身份（绑定成功后回到个人主页）。
- 登出：`GET/POST /logout`。
- 用户文档字段：`_id`、`uname`、`mail`、`gravatar`、`oauth_uid`、`priv` 等。

创建管理员（首次部署）：

```bash
python -m vj4.model.user add -1 admin dummy@example.com
python -m vj4.model.user set_superadmin -1
```

## 前端

前端产物由 `vj4/ui` 经 webpack 构建到 `vj4/.uibuild`：

```bash
yarn build            # 开发
yarn build:watch      # 监听
yarn build:production # 生产（带 hash）
```

页面级 JS 约定：`vj4/ui/pages/*.page.js` 中的 `NamedPage('route_name', ...)`
会与 handler 的 `data-page` 匹配。**该发现机制只扫描 `vj4/ui` 目录**，应用自定义
的 `*.page.js` 不会被打包；如需页面级 JS，请自行配置 webpack 并把
`resolve.alias.vj` 指向已安装的 `vj4/ui`，或改用应用静态目录中的普通脚本。

### 谁负责跑 `yarn build`

`yarn build` 是**框架自身的**构建，只在框架仓库里执行（那里才有 `package.json`、
`scripts/build/`、`vj4/ui/`）。使用框架的应用**不需要、也没有**这套工具链。

分发链路：

```
框架仓库  ──yarn build:production──▶  vj4/.uibuild/  ──python -m build──▶  wheel
                                                                              │
应用  ─────────────────────────  pip install 该 wheel  ─────────────────────┘
                            → 静态资源随包安装，应用侧无需 yarn
```

`setup.py`（`include_package_data=True`）与 `MANIFEST.in`
（`recursive-include vj4/.uibuild *`）已把 `.uibuild/` 一并打进包里。

注意：

- **分发请用 wheel，不要直接 `pip install git+...` 框架源码。** `.uibuild/` 在
  `.gitignore` 中，git 源码里没有构建产物；从源码构建会得到空的静态资源。
  正确做法：框架仓库 `yarn build:production && python -m build`，
  分发 `dist/*.whl`。
- 若要让应用完全不带这些文件，可把框架静态资源放到 CDN，用
  `create_app(cdn_prefix='https://cdn.example.com/')` 指向它。
- 只有当你想**改框架的 CSS/JS** 或添加自己的页面级 JS 时，才需要在应用里自建
  webpack（进阶用法）。

## 部署

```bash
yarn build:production
python -m vj4.server --listen=unix:/var/run/vj4.sock --prefork=4
# 或使用打包后的入口
vj4-server --listen=http://0.0.0.0:8888
```

环境变量（`docker-entrypoint.py`）以 `VJ_` 前缀映射为命令行参数，例如
`VJ_DB_HOST=mongo`、`VJ_CMDLINE_FLAGS="--debug"`。

### 关于 RabbitMQ

`vj4.service.bus`（跨进程广播）与 `vj4.service.queue` 依赖 RabbitMQ。可用
`use_mq=False` 完全不连接；若保持默认（`True`）而启动时连不上，框架**只记录
警告、不阻断启动**，此时：

- `vj4.service.event`（进程内事件）照常工作；
- 站内私信、跨进程实时推送等依赖 `bus` 的功能在本进程内可用、跨进程不可用。

生产环境如需多进程实时能力，请部署 RabbitMQ 并设置 `mq_host`/`mq_vhost`。
