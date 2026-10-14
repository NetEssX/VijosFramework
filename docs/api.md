# API 文档

按模块列出框架的公开接口。签名以源码为准；`*` 表示关键字参数。

## `vj4.app`

```python
create_app(*, app_modules=(), template_dirs=(), static_dirs=(),
           model_modules=(), include_framework_handlers=True,
           **option_overrides) -> Application
```

创建并返回应用单例（进程内唯一）。参数：

- `app_modules`：模块路径或模块对象的可迭代对象，导入以注册其路由。
- `template_dirs`：应用模板目录，追加在框架模板目录之后。
- `static_dirs`：应用静态目录；第一个挂 `/app-static/`，其余挂 `/app-static/<n>/`。
- `model_modules`：模块路径或模块对象；其 `ensure_indexes()`（若有）在启动时调用。
- `include_framework_handlers`：是否注册框架内置页面；置 `False` 只保留应用自己的路由。
- `option_overrides`：任意已定义的 option，在初始化前生效。常用：
  `use_db=False`（不连接 MongoDB，站点无状态）、`use_mq=False`（不连接消息队列）、
  `site_name`、`url_prefix`、`cdn_prefix`、`oauth_*`。

```python
class Application(aiohttp.web.Application)
```
框架应用类。`Application()` 无参构造等价于「只有框架内置功能」的站点。

```python
route(url, name)                 # 装饰器：注册 HTTP 路由，设置 NAME/TITLE
connection_route(prefix, name)   # 装饰器：注册 sockjs 端点
```

## `vj4.handler.base`

### 基类

| 类 | 说明 |
|---|---|
| `HandlerBase` | 会话、用户、权限、i18n、渲染的公共逻辑 |
| `Handler(web.View, HandlerBase)` | HTTP 请求处理器 |
| `OperationHandler(Handler)` | 按 `operation` 字段分派到 `post_<operation>()` |
| `Connection(sockjs.Session, HandlerBase)` | WebSocket 处理器 |

`Handler` 子类实现 `async def get(self, ...)` / `async def post(self, ...)`。

### HandlerBase 属性与方法

| 成员 | 说明 |
|---|---|
| `self.user` | 当前用户文档（未登录为 `builtin.USER_GUEST`） |
| `self.session` | 会话文档（dict-like），可能为空 |
| `self.locale` / `self.view_lang` | 当前语言 |
| `self.remote_ip` | 客户端 IP（受 `ip_header` 影响） |
| `self.csrf_token` | 当前会话的 CSRF 令牌 |
| `self.ui_context` / `self.user_context` | 注入前端的 JS 上下文 |
| `has_priv(priv)` / `check_priv(priv)` | 权限判断/断言 |
| `own(doc, field='owner_uid', priv=...)` | 资源归属判断 |
| `update_session(*, new_saved=False, **kwargs)` | 创建/更新会话，返回会话文档 |
| `delete_session()` / `clear_cookies(*names)` | 结束会话 |
| `render(template, **kwargs)` | 渲染 HTML 到响应 |
| `render_html(template, **kwargs)` | 返回渲染后的字符串（自动注入 `_`、`page_name`、`reverse_url`、`path_components`） |
| `json(obj)` / `json_or_render(t, **kw)` / `json_or_redirect(url, **kw)` | 按 `Accept` 决定输出 |
| `redirect(url)` / `binary(data, ...)` | 302 / 二进制下载 |
| `reverse_url(name, **kwargs)` | 由路由名生成 URL |
| `translate(text)`（模板内 `_(...)`） | 翻译 |
| `send_mail(mail, title, template, **kw)` | 用模板渲染并发送邮件 |
| `build_path(*args)` | 面包屑组件 |

### 装饰器

| 装饰器 | 作用 |
|---|---|
| `require_priv(priv)` | 校验权限，不足抛 `PrivilegeError` |
| `require_csrf_token` | 校验 `csrf_token` 表单字段 |
| `route_argument` | 把路径参数并入 kwargs |
| `get_argument` | 把查询参数并入 kwargs |
| `post_argument` | 把表单字段并入 kwargs（协程用） |
| `sanitize` | 按函数注解做类型转换/校验，失败抛 `InvalidArgumentError` |
| `limit_rate(op, period_secs, max_operations)` | 基于 `opcount` 的限流 |

装饰器顺序（由外到内）：`require_priv` → `require_csrf_token` → `sanitize`；
需要读取查询/表单参数时在外层加 `get_argument` / `post_argument`。

`OperationHandler` 的 `post()` 读取 `operation` 字段并调用 `post_<operation>(**其余字段)`。

## `vj4.db`

```python
await db.init()                  # 由 Application 调用（use_db=True 时）
db.is_initialized() -> bool      # 是否已连接；False 时 coll/fs 会抛 RuntimeError
db.coll(name) -> Collection      # 异步集合（aiomongo）
db.fs(name) -> GridFS            # GridFS 桶
```

## `vj4.model`

| 模块 | 关键接口 |
|---|---|
| `user` | `add(uid, uname, password, mail, regip)`、`add_by_oauth(oauth_uid, uname, mail, gravatar, regip)`、`get_by_uid/uname/mail/oauth_uid`、`get_multi`、`get_dict`、`set_password`、`change_password`、`check_password_by_uid`、`set_mail`、`set_by_uid`、`set_priv`、`set_superadmin`、`set_tags`、`set_cheat`、`set_commemorate`、`get_prefix_list`、`count`、`ensure_indexes`、投影常量 `PROJECTION_PUBLIC/VIEW/ALL` |
| `token` | 会话/令牌存储：`add/get/update/delete`、`get_session_list_by_uid`、`get_most_recent_session_by_uid`、`delete_by_uid`、`delete_by_hashed_id`、`ensure_indexes`；类型 `TYPE_SAVED_SESSION` / `TYPE_UNSAVED_SESSION` / `TYPE_LOSTPASS` |
| `system` | 全局单例文档：`setup`、`ensure_db_version`、`inc_user_counter`、`acquire_lock`/`release_lock`、`get`/`set`、`ensure_indexes` |
| `builtin` | 权限位 `PRIV_*`、`PRIVS`/`PRIVS_BY_KEY`、`DEFAULT_PRIV`、内置用户 `USER_SYSTEM`/`USER_GUEST`、`get_footer_extra_htmls()` |
| `blacklist` | IP 黑名单：`add`、`get`、`ensure_indexes` |
| `opcount` | 限流计数：`inc(op, ip, period_secs, max_operations)` |
| `message` | 站内私信：`add`、`add_reply`、`get_multi`、`delete`、`ensure_indexes` |
| `adaptor.setting` | 用户设置声明与读写：`SETTINGS_BY_KEY`、`SettingMixin.get_setting/set_settings` |

模型函数多用 `@argmethod.wrap` 包装，可直接 `python -m vj4.model.user <subcmd>` 调用。

## `vj4.service`

| 模块 | 接口 |
|---|---|
| `bus` | 跨进程广播（RabbitMQ）：`init`、`publish(key, value)`、`publish_throttle`、`subscribe(cb, keys)`、`unsubscribe` |
| `event` | 进程内事件：`publish`、`subscribe`、`unsubscribe`、`subscribes(keys)` 装饰器 |
| `mailer` | `send_mail(to, subject, content)`（HTML 正文，SMTP 配置见 options） |
| `smallcache` | 进程内 LRU 缓存：`init`、`get`/`get_direct`、`set_local`/`set_local_direct`、`unset_global` |
| `staticmanifest` | `init(dir)`、`get(name)`（静态资源哈希映射） |
| `queue` | AMQP 工作队列：`publish(key, **kwargs)`、`consume(key, on_message)` |

## `vj4.util`

| 模块 | 接口 |
|---|---|
| `options` | `define(name, default, help)`、属性式读取、`leftovers`。模块本身即单例，`create_app(**overrides)` 会写入其中的属性 |
| `json` | `encode` / `decode`（支持 ObjectId、datetime） |
| `misc` | 模板辅助：`markdown`（含 TeX 保护与 bleach 白名单）、`nl2br`、`paginate`、`format_size`、`format_seconds`、`base64_encode`、`gravatar_url`、`dedupe`、`is_digit` |
| `pagination` | `paginate(cursor, page, page_size) -> (docs, num_pages, count)` |
| `validator` | `check_uname` / `check_mail` / `check_password` / `is_password` 等 |
| `pwhash` | 口令哈希：`gen_salt` / `hash_vj4` / `check` / `need_upgrade` |
| `argmethod` | `wrap`（注册 CLI 子命令）、`invoke_by_args()` |
| `locale` | `get(lang)`、`VIEW_LANGS` |
| `tools` | `ensure_all_indexes(*extra_modules)`、`get_remote_ip(request)` |
| `useragent` / `geoip` | UA 解析 / IP 地理定位（可选） |

## `vj4.error`

均为异常类，继承自 `UserFacingError`（可安全展示给用户）或 `Error`。
常用：`ValidationError`、`InvalidArgumentError`、`CsrfTokenError`、
`PrivilegeError`、`ForbiddenError`、`NotFoundError`、`UserNotFoundError`、
`UserAlreadyExistError`、`OpcountExceededError`、`SendMailError`、
`InvalidTokenError`、`InvalidOperationError`、`DatabaseVersionMismatchError`。

`UserFacingError` 子类的实例属性：`http_status`、`message`（可 `format`）、
`template_name`（默认 `error.html`）。

## 模板环境

全局对象：`vj4`（包本身，用于访问 `vj4.model.builtin.*`、`vj4.util.options.*`）、
`static_url(name)`、`app_static_url(name)`、`paginate(page, num_pages)`、
`handler`（当前 handler）。此外 `render_html` 注入 `_`、`page_name`、
`page_title`、`reverse_url`、`datetime_span`、`path_components`。

过滤器：`nl2br`、`markdown`、`json`、`gravatar_url`、`format_size`、
`format_seconds`、`base64_encode`、`isdigit`。

## 前端上下文

`layout/html5.html` 注入两个全局对象：

- `UiContext`：`{csrf_token, cdn_prefix, url_prefix}`
- `UserContext`：`{uid}`
