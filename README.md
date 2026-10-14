# vj4

一个用于快速搭建网站应用的框架：aiohttp + Jinja2 + MongoDB，自带基础用户系统
（会话、权限、OAuth 登录）、服务层（邮件、缓存、事件总线）和一套前端资源。

开发者只需注册自己的 handler / 模板 / 模型即可建站，无需从零搭建认证与基础设施。

## 特性

- **可扩展的应用工厂**：`create_app()` 注入 handler 模块、模板目录、静态目录与模型模块。
- **基础用户系统**：会话、CSRF、权限位、用户资料，开箱即用。
- **OAuth 登录**：对接外部认证服务器（NetEssX），不含注册与密码登录。
  `/login` 发起授权、`/oauth/callback` 换取会话、`/oauth/bind` 关联账号。
- **服务层**：SMTP 邮件（aiosmtplib）、进程内事件、跨进程广播（RabbitMQ，可选）、
  小对象缓存、静态资源哈希清单。
- **工具库**：Markdown 渲染（含 TeX 保护与白名单清洗）、分页、JSON 编解码、
  i18n、校验、口令哈希、CLI 脚手架（`argmethod`）。
- **前端**：React / jQuery / Stylus / Webpack 构建的通用组件与布局。
- **内置功能页**：首页、用户详情、账号/偏好/安全设置、站内私信、管理后台、多语言。

## 环境要求

- Python 3.8+
- MongoDB 3.0+
- Node.js 10+ 与 Yarn（构建前端）
- RabbitMQ（可选，仅跨进程实时推送需要）

## 快速开始

```bash
pip install -r requirements.txt
yarn && yarn build

docker run -d --name mongo44 -p 127.0.0.1:27017:27017 mongo:4.4
python -m vj4.server --debug --db-host=localhost --db-port=27017
```

服务默认监听 `http://127.0.0.1:8888`。

创建管理员：

```bash
python -m vj4.model.user add -1 admin dummy@example.com
python -m vj4.model.user set_superadmin -1
```

## 用框架建站

```python
from aiohttp import web
from vj4 import app as vj4app
from vj4.handler import base


@app.route('/hello', 'hello')
class HelloHandler(base.Handler):
    async def get(self):
        self.render('hello.html')


def main():
    app = vj4app.create_app(
        app_modules=['my_site.handlers'],
        model_modules=['my_site.models'],
        template_dirs=['my_site/templates'],
        static_dirs=['my_site/static'],
        site_name='My Site',
        url_prefix='http://127.0.0.1:8080',
        oauth_client_id='oauth_xxxx',
        oauth_client_secret='xxxx',
    )
    web.run_app(app, port=8080)
```

完整可运行示例： [`examples/example_site`](examples/README.md)（覆盖框架各模块）。

## 文档

文档使用 Sphinx 编写，源码在 `docs/`：

```bash
pip install -r docs/requirements.txt
make -C docs html      # 产物：docs/_build/html/index.html
```

- 指南：[快速开始](docs/getting-started.rst) · [应用与配置](docs/application.rst) ·
  [路由与 Handler](docs/handlers.rst) · [模板 / 翻译 / 静态资源](docs/templates.rst) ·
  [数据模型](docs/data.rst) · [服务层](docs/services.rst) ·
  [认证与用户](docs/auth.rst) · [插件](docs/plugins.rst) ·
  [部署与分发](docs/deployment.rst)
- [API 参考](docs/api.rst)：由 autodoc 从源码与 docstring 生成。

## 目录结构

```
vj4/
├── app.py            # 应用工厂 create_app / Application / 路由装饰器
├── server.py         # 命令行入口 vj4-server
├── db.py error.py template.py mq.py
├── constant/         # 由 vj4/ui/constant/*.js 生成（已提交，便于免构建安装）
├── handler/          # base + 内置 handler（oauthclient / user / home / admin / misc / i18n）
├── model/            # user / token / system / builtin / blacklist / opcount / message
│   └── adaptor/      # setting 等
├── service/          # bus / event / mailer / smallcache / staticmanifest / queue
├── util/             # options / json / misc / pagination / validator / pwhash / argmethod ...
├── locale/           # 翻译 yaml
└── ui/               # 前端：templates / components / pages / static ...
examples/             # 示例站
docs/                 # 文档
```

## 命令行参数（节选）

| 参数 | 默认 | 说明 |
|---|---|---|
| `--listen` | `http://127.0.0.1:8888` | 监听地址 |
| `--debug` | `False` | 调试模式 |
| `--prefork` | `1` | 工作进程数 |
| `--db-host` / `--db-port` / `--db-name` | `localhost` / `27017` / `users` | 数据库 |
| `--url-prefix` | `https://accounts.netessx.com` | 站点根 URL |
| `--cdn-prefix` | `/` | CDN 前缀 |
| `--smtp-host` / `--smtp-user` / `--smtp-password` / `--mail-from` | - | 邮件 |

完整列表见 [docs/application.rst](docs/application.rst)。

## 生产部署

```bash
yarn build:production
python -m vj4.server --listen=unix:/var/run/vj4.sock --prefork=4
```

建议配合 Nginx 反向代理。

## 技术栈

- **后端**：Python / aiohttp / Jinja2 / MongoDB（aiomongo）
- **前端**：React / jQuery / Stylus / Webpack
- **消息**：RabbitMQ（aioamqp，可选）
- **邮件**：aiosmtplib

## 已知限制

- `aiomongo` 未发布到 PyPI，依赖以 git URL 声明，第三方 `pip install` 需要网络与
  git 访问权限。
- 前端页面级 JS 的自动发现仅覆盖 `vj4/ui` 目录（见 [docs/templates.rst](docs/templates.rst)）。

## 许可证

AGPL-3.0（见 [LICENSE](LICENSE)）。
