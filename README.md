# 智能错题本系统

基于 **Vue 3 + Flask** 前后端分离架构的教育类 Web 应用。集成 OCR 识别、AI 题目分析、错题管理、学习进度追踪、个性化推荐与知识图谱可视化能力，帮助学生高效整理错题、精准复习。

> **毕业设计项目** — 详细任务要求见 `任务书.md`

---

## 文档导航

| 文档 | 说明 |
|------|------|
| **README.md**（本文件） | 项目总览、架构、快速启动 |
| [docs/TESTING.md](docs/TESTING.md) | 测试文档（策略、用例清单、运行方式） |
| [docs/API.md](docs/API.md) | 后端 API 接口文档（全部端点详情） |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | 后端分层架构详解 |
| [docs/DOUBAO_GUIDE.md](docs/DOUBAO_GUIDE.md) | 豆包 AI 题目识别指南 |
| [docs/API_STATUS_REPORT.md](docs/API_STATUS_REPORT.md) | API 服务配置与可用性报告 |
| [docs/FRONTEND_STYLES.md](docs/FRONTEND_STYLES.md) | 前端各页面样式分布说明 |

---

## 核心功能

| 模块 | 说明 |
|------|------|
| **用户认证** | 注册、登录、JWT 鉴权，管理员独立体系 |
| **OCR 识别** | PaddleOCR (AI Studio) / 百度 OCR / 阿里云 OCR，用户自行管理密钥 |
| **AI 题目分析** | 豆包大模型 — 文本纠错、图片题目识别与解析 |
| **错题管理** | 录入、编辑、搜索、标签关联、归档、逻辑删除、导入导出 |
| **标签体系** | 树形层级标签（知识点 / 题型 / 错因），支持导入导出，系统标签只读，用户标签隔离 |
| **知识图谱** | 标签共现的力导向图可视化，节点显示掌握度 |
| **学习追踪** | 学习记录、掌握度评分、间隔重复复习计划 |
| **个性化推荐** | 多维度加权评分 + 薄弱点推理引擎，用户级权重配置 |
| **练习模式** | 推荐 / 自选题目作答，客观题自动判分，主观题自评 |
| **练习历史** | 每次练习自动保存为场次记录，支持回看题目与作答详情 |
| **管理后台** | 用户管理、系统统计、用户详情审查 |

---

## 技术栈

### 前端

| 技术 | 版本 | 用途 |
|------|------|------|
| Vue 3 | ^3.4.0 | 核心框架 (Composition API) |
| Vite | ^5.0.8 | 构建工具 |
| Vue Router 4 | ^4.2.5 | 前端路由 |
| Pinia | ^2.1.7 | 状态管理 |
| Element Plus | ^2.4.4 | UI 组件库 |
| ECharts | ^6.0.0 | 图表与知识图谱可视化 |
| Axios | ^1.6.2 | HTTP 客户端 |
| SCSS | — | 样式预处理 |

### 后端

| 技术 | 版本 | 用途 |
|------|------|------|
| Flask | ≥2.3 | Web 框架 |
| SQLAlchemy 2.x | ≥2.0 | ORM（scoped_session + teardown 自动清理） |
| Flask-JWT-Extended | ≥4.6 | JWT 认证（用户 / 管理员 token 隔离） |
| MySQL | 5.7+ | 生产数据库 |
| PyMySQL | ≥1.1 | MySQL 驱动 |
| Passlib + bcrypt | ≥1.7 | 密码哈希 |
| Pillow | ≥10.0 | 图片处理 |
| volcengine-python-sdk | ≥1.0 | 豆包 AI SDK |
| pytest | — | 单元测试框架 |

---

## 项目结构

```
errorbook/
├── README.md                     ← 本文件
├── 任务书.md                     # 毕业设计任务书
├── dev-tools.py                  # 统一开发工具（菜单式）
├── init_db.py                    # 数据库初始化脚本
│
├── docs/                         # 项目级文档
│   ├── TESTING.md                # 测试文档
│   ├── API.md                    # API 接口文档
│   ├── ARCHITECTURE.md           # 后端架构详解
│   ├── DOUBAO_GUIDE.md           # 豆包 AI 题目识别指南
│   └── API_STATUS_REPORT.md      # API 服务配置报告
│
├── database/                     # 数据库脚本
│   ├── init.sql.md               # 建表文档（当前结构含密码重置与逻辑删除字段）
│   ├── insert_test_data.sql.md   # 测试数据文档
│   └── generate_password_hash.py # 密码哈希生成工具
│
├── mistskebook/                  # ====== 后端服务（Flask）======
│   ├── app/
│   │   ├── __init__.py           # create_app() 工厂函数
│   │   ├── database.py           # ORM 模型 + Session（SQLAlchemy 2.x）
│   │   ├── controllers/          # 10 个控制器
│   │   ├── services/             # 11 个服务
│   │   ├── models/               # DTO 数据模型
│   │   ├── clients/              # 第三方 API 客户端
│   │   ├── config/               # AppSettings（.env 配置）
│   │   └── utils/                # 工具函数
│   ├── tests/                    # 单元测试（pytest + SQLite 内存库）
│   │   ├── conftest.py           # 测试 fixtures
│   │   └── test_*.py             # 10 个测试文件，用例数量以当前代码为准
│   ├── tools/                    # 开发 / 迁移脚本
│   ├── uploads/                  # 本地图片存储
│   ├── run.py                    # 启动入口
│   └── requirements.txt          # Python 依赖
│
└── frontend/                     # ====== 前端应用（Vue 3）======
    ├── src/
   │   ├── api/                  # 认证、错题、标签、学习、OCR、推荐、配置与管理端请求封装
    │   ├── components/           # 通用组件（OCR / 标签 / 错题）
    │   ├── layouts/              # MainLayout / AdminLayout
    │   ├── views/                # 17 个页面视图
    │   ├── router/               # 路由 + 权限守卫
    │   ├── store/modules/        # Pinia 状态
    │   └── styles/               # 全局 SCSS
    ├── package.json
    └── vite.config.js            # 开发代理 → localhost:5000
```

---

## 后端分层架构

```
请求 → Controller（参数校验 + JWT 鉴权）
          ↓
       Service（业务逻辑 + 事务管理）   ← 所有写操作: try / except / rollback
          ↓                ↓
       Database（ORM）    Client（OCR / AI / OSS）
```

### 服务层一览

| 服务 | 职责 |
|------|------|
| **AuthService** | 用户注册登录、管理员认证、用户增删改、密码管理 |
| **MistakeService** | 错题 CRUD、搜索、归档、逻辑删除、导入导出、统计分析 |
| **TagService** | 标签 CRUD（用户隔离）、树形结构、导入导出、统计 |
| **LearningService** | 学习进度更新、记录学习活动、练习场次管理、复习计划、统计 |
| **RecommendationService** | 预加载数据优化、多维度评分、每日/薄弱/智能推荐 |
| **ConfigService** | 系统配置 CRUD、用户级推荐权重（独立持久化）、API 密钥管理 |
| **KnowledgeGraphService** | 知识图谱构建（数据不足自动降级为预置树） |
| **OCRService** | OCR 识别路由（Paddle → 百度 → 阿里云） |
| **AIOptimizer** | AI 文本优化 |
| **ImageQuestionRecognizer** | AI 图片题目识别与分析 |
| **InferenceService** | 根因追溯、易混淆推断、薄弱簇推理 |

### 认证与权限

- 所有 `/api/*` 接口（除注册/登录）需 JWT `@jwt_required()`
- 管理员接口使用 `@admin_required`，JWT claim 中 `role=admin`
- 用户端与管理端 token 完全隔离

### 数据隔离

| 维度 | 策略 |
|------|------|
| 标签 | `user_id=NULL` 系统只读，`user_id=<uid>` 用户私有 |
| 错题 | 所有查询按 `user_id` 过滤，删除采用逻辑删除 |
| 推荐权重 | `user_recommendation_weights` 表，用户独立存储 |
| API 密钥 | 每个用户独立管理 |

---

## 数据库设计

### ER 关系概览

```
users ──1:N── mistakes ──M:N── tags（通过 mistake_tags）
  │              │
  ├──1:N── tags（user_id 标识所属）
  ├──1:N── learning_progress（按知识点追踪掌握度）
  ├──1:N── practice_sessions ──1:N── learning_records
  ├──1:N── api_configs（用户级 API 密钥）
  └──1:1── user_recommendation_weights（用户级推荐权重）

admins（独立管理员表）
system_config（全局键值配置）
tag_relationships（标签间关系: 先修 / 易混淆 / 关联）
```

### 核心表

| 表 | 说明 | 关键设计 |
|----|------|----------|
| **users** | 用户 | bcrypt 密码、role 字段、is_active 停用标志 |
| **admins** | 管理员 | 独立于 users，密码体系相同 |
| **tags** | 标签 | ENUM 4 种类型、user_id 区分系统/用户、parent_id 树形 |
| **tag_relationships** | 标签关系 | prerequisite / confusable / related + weight |
| **mistakes** | 错题 | options(JSON)、question_type(5种ENUM)、difficulty(1-5)、`is_archived` + `is_deleted` 双状态 |
| **mistake_tags** | 错题-标签 | 多对多关联 |
| **learning_progress** | 学习进度 | mastery_level(陌生/熟悉/掌握)、mastery_score(0-1) |
| **practice_sessions** | 练习场次 | 练习类型、正确率、用时统计 |
| **learning_records** | 学习记录 | 单次答题：正误、得分、用时 |
| **system_config** | 系统配置 | 键值对存储 |
| **api_configs** | API 配置 | provider_type + config_data(JSON) + is_active |
| **user_recommendation_weights** | 用户推荐权重 | user_id(UNIQUE) + weights(JSON)，新用户自动使用默认值 |

### 预设标签体系

- **知识点**（14 个）：时态、语态、从句、非谓语动词、虚拟语气、情态动词、冠词、代词、介词……
- **题型**（7 个）：单项选择、完形填空、阅读理解、语法填空、短文改错、书面表达、翻译
- **错因**（6 个）：粗心大意、概念混淆、知识遗忘、理解偏差、审题不清、时间不足

---

## 前端页面

| 路径 | 页面 | 权限 |
|------|------|------|
| `/login` | 用户登录 | 公开 |
| `/register` | 用户注册 | 公开 |
| `/admin/login` | 管理员登录 | 公开 |
| `/dashboard` | 首页仪表盘（统计 + 推荐） | 用户 |
| `/mistakes` | 错题管理 | 用户 |
| `/tags` | 标签管理 | 用户 |
| `/analysis` | 数据分析（图表） | 用户 |
| `/practice` | 练习答题 | 用户 |
| `/practice-history` | 练习历史（场次列表+详情） | 用户 |
| `/knowledge-graph` | 知识图谱可视化 | 用户 |
| `/settings/profile` | 个人设置 | 用户 |
| `/settings/system` | 系统配置（权重调整） | 用户 |
| `/settings/api` | API 密钥管理 | 用户 |
| `/admin/dashboard` | 管理后台概览 | 管理员 |
| `/admin/users` | 用户管理列表 | 管理员 |
| `/admin/users/:id` | 用户详情 | 管理员 |

---

## 快速启动

### 环境要求

- Python 3.8+、Node.js 16+、MySQL 5.7+

### 1. 数据库

```bash
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS mistake_book CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
mysql -u root -p mistake_book < database/init.sql
```

说明：仓库中的数据库文档文件为 `database/init.sql.md`。若本地使用独立 `.sql` 初始化脚本，请确保其结构与 ORM 保持一致，包括 `password_reset_requests`、`mistakes.is_deleted`、`mistakes.deleted_at` 等字段。

### 2. 后端

```bash
cd mistskebook
# 创建 .env                # 填写数据库连接与 API 配置
pip install -r requirements.txt
python run.py               # http://localhost:5000
```

### 3. 前端

```bash
cd frontend
npm install
npm run dev                 # http://localhost:8080（自动代理到后端）
```

### 4. 运行测试

```bash
cd mistskebook
python -m pytest tests/ -v            # 运行全部 158 条测试
python -m pytest tests/ -v --tb=short # 简洁输出
python -m pytest tests/test_auth_service.py -v  # 只运行认证测试
```

> 详细测试说明见 [docs/TESTING.md](docs/TESTING.md)

### 测试账号

| 用户名 | 密码 | 角色 |
|--------|------|------|
| test | 123456 | 用户端普通用户 |
| student | 123456 | 用户端普通用户 |
| admin | 123456 | 用户端普通用户 |
| admin | admin123456 | 管理端管理员 |

---

## 导入导出说明

### 错题导入导出

- 错题导出接口为 `GET /api/mistakes/export`，当前导出的是“未归档且未逻辑删除”的错题。
- 导出字段包含：`question`、`correct_answer`、`options`、`user_wrong_answer`、`analysis`、`question_type`、`difficulty`、`source`、`created_at`、`tags`。
- 错题导入接口为 `POST /api/mistakes/import`，支持 JSON 数组，单次最多 500 条。
- 导入事务策略为“单条原子、批量部分成功”：单条错题及其标签写入失败时仅回滚当前条，不影响其他条目。
- 导入时缺失的标签会按普通标签创建并关联。

当前限制：

- 错题导出不会带出学习记录、练习场次、掌握度、归档状态、逻辑删除状态。
- 若错题带有图片，仅导出 `image_path` 字符串，不会导出图片二进制文件本身。
- 标签在错题导出中仅以名称数组形式保存，无法单独恢复标签树层级语义。

### 标签导入导出

- 标签导出接口为 `GET /api/tags/export`。
- 当前导出字段包含：`name`、`type`、`parent_name`、`is_system`。
- 标签导入接口为 `POST /api/tags/import`，服务端当前实际消费的核心字段是 `name`、`type`、`parent_id`。
- 前端文件导入目前会将 JSON 数据映射为 `name + type`，不会保留 `parent_name` 到导入请求中。

当前限制：

- “标签导出再导入”目前不能完整还原树结构，导出的 `parent_name` 在现有导入链路中不会被真正用于重建父子关系。
- 系统标签和用户标签的来源信息无法通过当前导入格式完整 round-trip 恢复；导入创建的新标签默认归当前用户所有。

---

## 环境变量（.env）

```env
# ===== 必填 =====
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=mistake_book
JWT_SECRET=your-secret-key
JWT_EXPIRATION=86400

# ===== 可选（按需配置）=====
BAIDU_API_KEY=                  # 百度 OCR
BAIDU_SECRET_KEY=
ALIYUN_ACCESS_KEY_ID=           # 阿里云 OCR
ALIYUN_ACCESS_KEY_SECRET=
ALIYUN_OSS_ACCESS_KEY_ID=       # 阿里云 OSS（图片云存储）
ALIYUN_OSS_ACCESS_KEY_SECRET=
ALIYUN_OSS_BUCKET=
ALIYUN_OSS_ENDPOINT=
DOUBAO_API_KEY=                 # 豆包 AI
AISTUDIO_ACCESS_TOKEN=          # PaddleOCR AI Studio
```

---

## 许可证

此项目仅供学习和参考使用。
