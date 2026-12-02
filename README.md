# VijosFramework（vjf）

VijosFramework（简称 **vjf**）是一个用于快速搭建网站应用的框架：aiohttp + Jinja2 + MongoDB，自带基础用户系统
（会话、权限、OAuth 登录）、服务层（邮件、缓存、事件总线）和一套前端资源。

开发者只需注册自己的 handler / 模板 / 模型即可建站，无需从零搭建认证与基础设施。

[GitHub](https://github.com/NetEssX/VijosFramework) · [PyPI](https://pypi.org/project/vjf/) · [Issues](https://github.com/NetEssX/VijosFramework/issues)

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

从 PyPI 安装（发布名为 `vjf`，完整名为 VijosFramework）：

```bash
pip install vjf
vjf-server --debug --db-host=localhost --db-port=27017
```

从源码开发：

```bash
pip install -r requirements.txt
yarn && yarn build

docker run -d --name mongo44 -p 127.0.0.1:27017:27017 mongo:4.4
python -m vj4.server --debug --db-host=localhost --db-port=27017
```

> 分发包名为 `vjf`，Python 导入包名仍为 `vj4`，以兼容已有代码；
> 命令行提供 `vjf-server`（并保留 `vj4-server` 别名）。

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
        handlers=['my_site.handlers'],
        models=['my_site.models'],
        template_dirs=['my_site/templates'],
        static_dirs=['my_site/static'],
        site_name='My Site',
        url_prefix='http://127.0.0.1:8080',
        oauth_client_id='oauth_xxxx',
        oauth_client_secret='xxxx',
    )
    web.run_app(app, port=8080)
```

完整可运行示例：[`examples/example_site`](https://github.com/NetEssX/VijosFramework/tree/main/examples/example_site)（覆盖框架各模块）。

## 文档

- 单页教程（推荐先读）：[使用文档 USAGE.md](https://github.com/NetEssX/VijosFramework/blob/main/USAGE.md)
- 详细 Sphinx 文档：源码在 `docs/`：

```bash
pip install -r docs/requirements.txt
make -C docs html      # 产物：docs/_build/html/index.html
```

- 指南：[快速开始](https://github.com/NetEssX/VijosFramework/blob/main/docs/getting-started.rst) · [应用与配置](https://github.com/NetEssX/VijosFramework/blob/main/docs/application.rst) ·
  [路由与 Handler](https://github.com/NetEssX/VijosFramework/blob/main/docs/handlers.rst) · [模板 / 翻译 / 静态资源](https://github.com/NetEssX/VijosFramework/blob/main/docs/templates.rst) ·
  [数据模型](https://github.com/NetEssX/VijosFramework/blob/main/docs/data.rst) · [服务层](https://github.com/NetEssX/VijosFramework/blob/main/docs/services.rst) ·
  [认证与用户](https://github.com/NetEssX/VijosFramework/blob/main/docs/auth.rst) · [插件](https://github.com/NetEssX/VijosFramework/blob/main/docs/plugins.rst) ·
  [部署与分发](https://github.com/NetEssX/VijosFramework/blob/main/docs/deployment.rst)
- [API 参考](https://github.com/NetEssX/VijosFramework/blob/main/docs/api.rst)：由 autodoc 从源码与 docstring 生成。

## 目录结构

```
vj4/
├── app.py            # 应用工厂 create_app / Application / 路由装饰器
├── server.py         # 命令行入口 vjf-server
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

完整列表见 [docs/application.rst](https://github.com/NetEssX/VijosFramework/blob/main/docs/application.rst)。

## 生产部署

```bash
yarn build:production
vjf-server --listen=unix:/var/run/vjf.sock --prefork=4
```

建议配合 Nginx 反向代理。

## 技术栈

- **后端**：Python / aiohttp / Jinja2 / MongoDB（aiomongo）
- **前端**：React / jQuery / Stylus / Webpack
- **消息**：RabbitMQ（aioamqp，可选）
- **邮件**：aiosmtplib

## 开发与测试

离线回归测试不依赖 MongoDB 或 RabbitMQ：

```bash
python -m unittest \
  vj4.test.test_app vj4.test.test_misc vj4.test.test_pwhash \
  vj4.test.test_validator vj4.test.test_smallcache.OfflineTest -v
```

`vj4.test.test_model` 是模型层集成测试，需要本地 MongoDB 与 RabbitMQ（CI 使用
MongoDB 4.4 与 RabbitMQ 服务容器）。`vj4/test/test_app.py` 会以
`use_db=False` 启动应用并断言 `/`、`/about`、`/lang`、`/user` 等页面的行为；
新增路由或修改公开页面行为时请同步更新。

## 已知限制

- 前端页面级 JS 的自动发现仅覆盖 `vj4/ui` 目录（见 [docs/templates.rst](https://github.com/NetEssX/VijosFramework/blob/main/docs/templates.rst)）。
- `aiomongo` 0.1.1 已 vendored 到 `vj4/_vendor/aiomongo`（Apache-2.0），安装时不再需要
  git 或访问 GitHub。

## 许可证

AGPL-3.0（见 [LICENSE](https://github.com/NetEssX/VijosFramework/blob/main/LICENSE)）。
