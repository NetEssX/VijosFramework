# 示例站 Example Site

用 `vj4` 框架搭出的一个可运行站点，覆盖框架的各个模块，既可作为参考，也可
作为改动后的冒烟测试。

> 另有一个更小的示例 [`examples/minimal_site`](../minimal_site)：
> 不连 MongoDB、也不连消息队列，适合作为简单站点（或说「框架能跑起来」）的起点：
>
> ```bash
> cd examples && python -m minimal_site     # http://127.0.0.1:8081/
> ```

## 运行

```bash
# 1. 构建前端产物（生成 vj4/.uibuild，框架 CSS/JS 由此提供）
yarn build

# 2. 起 Mongo（框架用 MongoDB 存用户/会话）
docker run -d --name mongo44 -p 127.0.0.1:27017:27017 mongo:4.4

# 3a. 在仓库根目录运行
python -m examples.example_site

# 3b. 或在 examples 目录内运行
cd examples && python -m example_site
```

> 在 `examples/` 目录内不能用 `examples.example_site` 这个路径 —— 那里 `examples`
> 本身不在 `sys.path` 上。`__main__.py` 会按实际加载的包名解析 handler/model 模块，
> 两种方式都可用；从 `examples/` 运行时它还会把仓库根加入 `sys.path`，因此无需先
> `pip install`（但依赖仍需装好）。

打开 <http://127.0.0.1:8080/>。

## 页面与覆盖的模块

| 路径 | 说明 | 覆盖的框架能力 |
|---|---|---|
| `/` | 框架首页 | 内置 `handler/home.py`、会话、游客/登录态 |
| `/hello` | 最简自定义页面 | `create_app(plugins=[...])`、`base.Handler`、插件模板目录 |
| `/notes` | 分页列表 | 自定义 model、`db.coll`、`util.pagination.paginate`、`json_or_render`、模板 `paginator` 宏、`datetime_span` |
| `/notes/new` | 新建（POST） | `OperationHandler`、`require_priv`、`require_csrf_token`、`sanitize`、`event`/`bus` 发布 |
| `/api/notes` | JSON 接口 | `self.json`、`Accept` 内容协商 |
| `/demo` | 框架能力演示 | 模板过滤器（`markdown` / `nl2br` / `format_size` / `format_seconds` / `json`）、`smallcache`、i18n、`app_static_url` |
| `/demo/preview` | 渲染预览（POST） | 普通 Handler 的 `post_argument`、`misc.markdown` |
| `/demo/ws` | 实时推送 | `connection_route` + `base.Connection` + `event`（进程内）/`bus`（需 RabbitMQ） |
| `/app-static/example.js` | 应用静态资源 | 插件 `STATIC_DIR` + `app_static_url` |
| `/home/messages` | 站内信 | `vj4.plugins.messages` 插件（可单独启停），`plugin_enabled()` 控制模板入口 |
| `/login`、`/oauth/callback` | OAuth 登录 | 框架内置 OAuth 客户端 |

## 目录结构

```
examples/example_site/              # 这个包本身就是插件
├── __init__.py                     # NAME / TEMPLATES_DIR / STATIC_DIR / ensure_indexes
├── __main__.py                     # 取到插件模块并 create_app(plugins=[...])
├── handlers.py                     # 全部自定义路由
├── models.py                       # 自定义模型（ensure_indexes 自动建索引）
├── templates/                      # 应用模板（extends 框架 layout）
│   ├── example_hello.html
│   ├── example_notes.html
│   └── example_demo.html
└── static/example.js               # 应用静态脚本（JSON API / WebSocket / POST 演示）
```

## 配置（.env）

示例站从环境变量读配置，并支持 `.env` 文件：

```bash
cp examples/example_site/.env.example examples/example_site/.env
# 编辑 .env 后启动
cd examples && python -m example_site
```

优先级（高到低）：**真实环境变量** > `.env`（先找 `example_site/.env`，再找仓库根的 `.env`）> 代码里的默认值。

可用键：`VJ_SITE_NAME`、`VJ_URL_PREFIX`、`VJ_PORT`、`VJ_LOGO_URL`、
`VJ_DB_HOST` / `VJ_DB_PORT` / `VJ_DB_NAME`、`VJ_USE_DB`、`VJ_MQ_HOST`、`VJ_USE_MQ`、
`VJ_OAUTH_CLIENT_ID` / `VJ_OAUTH_CLIENT_SECRET` / `VJ_OAUTH_AUTH_BASE`。

解析器是入口文件里自带的极简实现（**不引入第三方依赖**）：支持 `KEY=VALUE`、`#` 注释、
可选的 `export ` 前缀与包裹引号，并且**不覆盖**已经存在的环境变量 —— 所以
`VJ_OAUTH_CLIENT_ID=xxx python -m example_site` 这类临时覆盖总是生效。

`.env` 已在 `.gitignore` 里；`.env.example` 会入库。

## 关键点

- **插件即模块**：`create_app(plugins=[example_site, messages])`。导入模块本身就是
  注册 —— `handlers.py` 里 `@app.route(url, name)` 装饰 `base.Handler` 子类。
- **模板 / 静态 / 索引**：插件用 `TEMPLATES_DIR` / `STATIC_DIR` 属性声明目录，
  用 `ensure_indexes()` 建索引，无需额外注册调用。
- **模板搜索路径**：框架目录在前、插件目录在后；插件可新增模板，不覆盖同名模板。
- **静态资源**：第一个声明 `STATIC_DIR` 的插件挂 `/app-static/`，模板用
  `app_static_url('example.js')`。
- **前端**：示例复用框架已构建的 `vj4/ui` 产物，不需要自己的 webpack。
  若需页面级 JS（`*.page.js`），要自行配置 webpack 并把 `resolve.alias.vj`
  指向已安装的 `vj4/ui`（进阶用法）。

## 接入 OAuth 登录

示例默认不启用登录。在认证服务器（NetEssX）注册应用后，填入 `__main__.py`：

```python
vj4app.create_app(
    ...,
    oauth_client_id='oauth_xxxxxxxx',
    oauth_client_secret='xxxxxxxx',
    oauth_auth_base='https://accounts.netessx.com',
    url_prefix='http://127.0.0.1:8080',   # 用于推导回调地址
)
```

回调地址默认为 `<url_prefix>/oauth/callback`，需与认证服务器上登记的
Redirect URI 一致（或用 `oauth_redirect_uri` 覆盖）。
