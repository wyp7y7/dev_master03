# 云栖高定 · 官网与后台管理系统

高定礼服品牌「云栖高定」的官方网站与后台管理系统。品牌定位：传承我国匠心的女装高定礼服工坊，核心特征为一人一版、全定制工艺、手工刺绣与珠绣细节、全球甄选奢品面料。

商业模式：纯品牌展示 + 定制询盘 / 预约量体 / 预约试穿，**无在线交易、无 C 端注册登录、单一管理员、仅中文**。

---

## 技术栈

- **后端**：FastAPI（ASGI）+ Uvicorn + SQLAlchemy 2.0（ORM）+ Pydantic（校验）+ python-jose（JWT）+ passlib/bcrypt（密码哈希）
- **数据库**：SQLite（`api/tp_couture.db`，零运维、开箱即用）
- **前端**：原生 HTML / CSS / JavaScript（无构建步骤），前台 `api/static/index.html`、后台 `api/static/admin.html`
- **静态资源**：FastAPI `StaticFiles` 直接托管 `api/static/`

---

## 目录结构

```
dev_master03/
├── api/                      # 后端服务（FastAPI）
│   ├── app/
│   │   ├── main.py           # 应用入口：路由注册、静态托管、启动 seed
│   │   ├── models.py         # ORM 模型（10 张表）
│   │   ├── schemas.py        # Pydantic 请求/响应模型
│   │   ├── database.py       # 引擎、会话、Base
│   │   ├── config.py         # 运行时配置（读取 .env）
│   │   ├── deps.py           # 鉴权依赖（令牌校验 + 角色校验 RBAC 双门禁）
│   │   ├── security.py       # 密码哈希、JWT 签发/校验
│   │   ├── seed.py           # 初始数据（部门/管理员/站点设置/内容块/系列）
│   │   └── routers/          # 9 个路由模块
│   ├── static/               # 前端静态文件（前台/后台 HTML、上传目录）
│   ├── tp_couture.db         # SQLite 数据库文件
│   ├── requirements.txt
│   └── .venv/                # 虚拟环境（首次启动自动创建）
├── docs/                     # 产品与开发文档（PRD / UI-UX / 技术 / 数据库 / 各阶段报告）
├── README.md                 # 本文件
└── start.bat                 # Windows 一键启动脚本
```

---

## 环境要求

- Windows（脚本面向 Windows；Linux/macOS 可手动启动，见下）
- Python 3.11+（建议 3.11；脚本会自动创建 `.venv` 并安装依赖）

---

## 快速启动

### 方式一：一键启动（Windows）

双击项目根目录的 **`start.bat`**，脚本会自动完成：

1. 终止此前运行的同一应用实例（避免端口冲突）；
2. 若 `.venv` 不存在则创建虚拟环境；
3. 安装 `requirements.txt` 依赖；
4. 从 `8000` 起探测可用端口（最多到 `8030`），启动 Uvicorn；
5. 等待后端就绪后，自动打开后台管理页。

启动后控制台会显示访问地址（如 `http://localhost:8000`）。

> 注意：若端口 `8000` 已被**其他不匹配 `app.main:app` 的进程**占用，脚本会自动顺延到 `8001`…`8030`；访问地址以控制台输出为准。

### 方式二：手动启动

```bash
cd api
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

> 手动启动前，请先确认 `8000` 端口未被旧实例占用；或直接用 `--port 8001` 指定空闲端口。

---

## 访问地址

| 页面 | 地址 | 说明 |
| --- | --- | --- |
| 前台官网 | `http://localhost:<端口>/static/index.html` | 品牌展示、作品浏览、预约提交 |
| 后台管理 | `http://localhost:<端口>/static/admin.html` | 作品/预约/内容/媒体/用户等管理 |
| API 文档 | `http://localhost:<端口>/docs` | FastAPI 自动生成的 Swagger 文档 |
| 交互式 API | `http://localhost:<端口>/redoc` | ReDoc 文档 |

### 默认管理员账号

| 项 | 值 |
| --- | --- |
| 用户名 | `admin` |
| 密码 | `tpadmin123` |

> 密码来自 `api/app/config.py` 的 `ADMIN_PASSWORD` 默认值，可通过环境变量 `.env` 覆盖。
> 登录后请务必在「设置 / 修改密码」中修改。

---

## 功能概览

### 前台（品牌展示 + 预约）

| 页面 | 模块构成 |
| --- | --- |
| 首页 | Hero 区（4 图自动轮播）、精选作品、匠心工艺、定制旅程引导、社交媒体墙 |
| 关于品牌 | Hero 区、品牌缘起、一人一版·全定制工艺、全球甄选面料、东方审美 |
| 礼服作品 | Hero 区 + 作品列表（按场景独立分页，每页 3 件；详情为整页视图） |
| 定制旅程 | Hero 区 + 咨询 / 量体 / 试穿 / 交付 四步（含周期标签） |
| 联系我们 | Hero 区 + 联系信息（工坊环境图片、营业时间等） |

- **全站 Hero 区后台可编辑**：各页 Hero 的标题、描述（含背景图）均由后台「内容管理」驱动，无数据时回退静态兜底文案。
- **导航栏**：纯白固定顶栏，品牌名居左 / 菜单居中 / 预约入口居右；高度已加高，与 Hero 大图比例更协调。

### 后台（管理）

- **图片上传**：系列封面图为**单图上传控件**（有值显图、无值显上传按钮）；作品图片（`w_images`）与内容区块图片（`images`）为**多图上传画廊**（缩略图网格，可单张删除、可继续添加）。上传复用 `POST /api/media/upload`，图片存于 `api/static/uploads/`，前台与后台均可访问。
- **多图拖拽排序**：画廊内图片支持鼠标拖拽调整顺序（拖动时半透明、目标位置显示插入指示线、松手后平滑重排），保存后按新顺序存储。
- **内容管理**：可编辑各页 Hero 区块（`story.hero` / `works.hero` / `journey.hero` / `contact.hero`）与首页新增的 `home.featured`（精选作品）、`home.journey_guide`（定制旅程引导）。
- 其余：作品 / 系列 / 预约 / 媒体库 / 用户与角色（RBAC）管理。

---

## 数据库与初始化

- 数据库文件：`api/tp_couture.db`（SQLite）。
- 应用启动时由 `main.py` 调用 `ensure_initial_data()` 自动建表并填充初始数据：
  - 部门树（顶级部门 + 工艺组等）；
  - 初始管理员（`admin`，角色 `admin`）；
  - 站点品牌设置（品牌名、简介、联系方式等）；
  - 内容区块：首页（`hero` / `featured` / `journey_guide` / `craft` / `social`）、关于品牌（`hero` / `intro` / `heritage` / `materials_global` / `aesthetics`）、礼服作品（`hero`）、定制旅程（`hero` / `step1`–`step4`）、联系我们（`hero` / `info`）；
  - 4 个作品系列（婚礼 / 红毯 / 晚宴 / 典礼），并据此回填 12 件演示作品的系列归属。
- `python -m app.seed` 可单独重跑初始化（幂等，重复执行安全）。

> 数据模型以 `docs/云栖高定_数据库设计文档.md` 为准；ORM 定义与磁盘库列级一致，无需手动迁移。

---

## 本期开发改动摘要（基于 4 份文档的精修）

> 详细过程见 `docs/` 下各阶段报告；代码改动均带中文注释便于审核。

| 阶段 | 文件 | 改动 |
| --- | --- | --- |
| 阶段 1 · 后端补齐 | `api/app/seed.py` | 新增 4 个作品系列并回填 12 件作品系列归属；补 `__main__` 守卫支持独立执行 |
| 阶段 2 · 后台精修 | `api/static/admin.html` | 预约详情对 viewer 收敛为只读（禁用状态/备注、隐藏保存）；用户管理禁用「自己 / admin」行的删除 |
| 阶段 3 · 前台精修 | `api/static/index.html` | 品牌故事 `intro` 区块接入后台动态内容（加锚点 + 覆盖逻辑），后台改动即时反映前台 |

后台与前台原型已高度符合《UI-UX 设计规范》，其余模块字段与交互经核对一致、无需改动。

---

## 已知限制

1. **JWT 密钥为开发占位值**：`config.py` 的 `SECRET_KEY` 默认为 `dev-insecure-secret-change-me`，上线前必须通过 `.env` 替换为强随机值。
2. **CORS 默认放开**：`CORS_ORIGINS` 默认为 `*`，生产环境应限定为官网域名。
3. **演示数据**：作品、内容区块为演示数据，需在前台/后台替换为真实素材。
4. **单管理员模型**：按需求为单一管理员，无 C 端注册登录；RBAC 三角色（admin/editor/viewer）已内置但生产仅需 admin。
5. **无自动化测试套件**：当前验证为脚本化端到端冒烟，建议后续补充 pytest 单测。
6. **响应式**：前后台在移动端的响应式表现维持原型现状，未做专项适配。

---

## 后续建议

- 部署前替换 `SECRET_KEY`、收紧 `CORS_ORIGINS`、配置 HTTPS。
- 补充 pytest 接口测试，将阶段 4 的端到端脚本固化为回归用例。
- 接入邮件通知（配置项已预留 `MAIL_*`），使预约提交后自动提醒管理员。
- 视运营需要补充「基础 SEO meta」「作品详情页预带预约上下文」等增强（本期未实施）。

---

## 文档索引

> 文档版本：**v1.5**（2026-08-28）

- `docs/云栖高定_官网PRD.md` — 产品需求文档（v1.5）
- `docs/云栖高定_UI-UX设计规范文档.md` — UI/UX 设计规范（v1.5）
- `docs/云栖高定_开发技术文档.md` — 开发技术文档（含 API 契约，v1.5）
- `docs/云栖高定_数据库设计文档.md` — 数据库设计文档（v1.5）
- `docs/云栖高定_项目开发实施方案.md` — 总体实施方案
- `docs/云栖高定_阶段0_基线核查报告.md` ～ `阶段4_联调验证报告.md` — 各阶段执行报告
