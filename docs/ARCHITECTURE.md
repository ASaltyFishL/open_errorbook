# 后端架构文档

## 概述

后端采用 **SCM 分层架构**（Service-Controller-Model），借鉴传统 Java SSM 架构的分层理念，在 Flask 项目中实现清晰的职责隔离。所有业务逻辑集中在 Service 层，Controller 仅负责参数校验与路由分发，Client 封装第三方 API 调用。

## 技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| Flask | ≥2.3 | Web 框架 |
| SQLAlchemy 2.x | ≥2.0 | ORM（scoped_session + teardown 自动清理） |
| Flask-JWT-Extended | ≥4.6 | JWT 认证（用户/管理员 token 隔离） |
| MySQL | 5.7+ | 生产数据库 |
| PyMySQL | ≥1.1 | MySQL 驱动 |
| Passlib + bcrypt | — | 密码哈希 |
| Pillow | ≥10.0 | 图片处理 |
| volcengine-python-sdk | ≥1.0 | 豆包 AI SDK |
| pytest | — | 单元测试（SQLite 内存库） |

## 目录结构

```
mistskebook/
├── app/
│   ├── __init__.py              # Flask 应用工厂 (create_app)
│   ├── database.py              # ORM 模型 + scoped_session
│   ├── controllers/             # 控制层（10 个 Blueprint）
│   │   ├── admin_controller.py     # 管理后台（用户管理、统计）
│   │   ├── auth_controller.py      # 用户注册/登录、管理员登录
│   │   ├── config_controller.py    # 系统配置、API 密钥管理
│   │   ├── learning_controller.py  # 学习进度、练习场次、复习计划
│   │   ├── mistake_controller.py   # 错题 CRUD、搜索、导出、统计分析
│   │   ├── ocr_controller.py       # OCR 识别（多引擎路由）
│   │   ├── pages_controller.py     # 静态页面路由
│   │   ├── question_controller.py  # AI 题目识别与分析
│   │   ├── recommendation_controller.py # 个性化推荐
│   │   └── tag_controller.py       # 标签 CRUD、树形结构、导入
│   ├── services/                # 服务层（11 个服务）
│   │   ├── ai_optimizer.py         # AI 文本优化（豆包）
│   │   ├── auth_service.py         # 认证：注册、登录、密码、用户管理
│   │   ├── config_service.py       # 系统配置、推荐权重（用户级）、API 密钥
│   │   ├── inference_service.py    # 根因追溯、易混淆推断、薄弱簇推理
│   │   ├── knowledge_graph_service.py # 知识图谱构建与统计
│   │   ├── learning_service.py     # 学习进度、练习场次、复习计划
│   │   ├── mistake_service.py      # 错题 CRUD、搜索、统计分析
│   │   ├── ocr_service.py          # OCR 编排（Paddle→百度→阿里云）
│   │   ├── question_service.py     # AI 图片题目识别
│   │   ├── recommendation_service.py # 多维度加权推荐
│   │   └── tag_service.py          # 标签 CRUD、树形结构、导入
│   ├── models/                  # DTO 数据模型
│   │   ├── ocr_result.py           # OCR 结果模型
│   │   └── question_result.py      # 题目识别结果模型
│   ├── clients/                 # 第三方 API 客户端
│   │   ├── aliyun_ocr_client.py    # 阿里云 OCR
│   │   ├── aliyun_oss_client.py    # 阿里云 OSS（图片存储）
│   │   ├── baidu_ocr_client.py     # 百度 OCR
│   │   ├── doubao_client.py        # 豆包 AI（火山引擎）
│   │   └── paddle_ocr_client.py    # PaddleOCR（AI Studio）
│   ├── config/
│   │   └── settings.py             # AppSettings（从 .env 加载）
│   └── utils/
│       └── image_utils.py          # 图片处理工具
├── tests/                       # 单元测试（10 个文件，用例数量以当前代码为准）
│   ├── conftest.py                 # Fixtures（SQLite 内存库 + 种子数据）
│   └── test_*.py
├── tools/                       # 开发/迁移脚本
├── uploads/                     # 本地图片存储
├── run.py                       # 启动入口（推荐）
├── app.py                       # 兼容入口
└── requirements.txt
```

---

## 分层架构详解

### 请求流程

```
HTTP 请求
  → Controller（Blueprint 路由、参数校验、JWT 鉴权）
       → Service（业务逻辑、事务管理、异常封装）
            → Database（ORM 模型、Session）
            → Client（OCR / AI / OSS 第三方调用）
  ← JSON 响应
```

### 1. Controller 层

**路径**: `app/controllers/`

- 使用 Flask Blueprint 按功能模块组织路由
- 负责请求参数提取、校验、调用 Service、构造 JSON 响应
- 不包含业务逻辑
- 通过 `@jwt_required()` / `@admin_required` 控制权限

```python
# 典型示例：mistake_controller.py
@mistake_bp.route("/api/mistakes", methods=["GET"])
@jwt_required()
def get_mistakes():
    user_id = int(get_jwt_identity())
    page = request.args.get("page", 1, type=int)
    page_size = request.args.get("page_size", 20, type=int)
    keyword = request.args.get("keyword")

    db = get_db()
    svc = MistakeService(db)
    result = svc.get_mistakes_by_user(user_id, page=page, page_size=page_size, keyword=keyword)
    return jsonify({"success": True, "mistakes": result["items"], "total": result["total"]})
```

### 2. Service 层

**路径**: `app/services/`

- 所有核心业务逻辑集中于此
- 通过构造函数接收 `db` Session（依赖注入）
- 写操作统一 `try / except / db.rollback()`，保证事务一致
- 不直接处理 HTTP 请求/响应

```python
# 典型示例：tag_service.py
class TagService:
    def __init__(self, db):
        self.db = db

    def create_tag(self, name, tag_type, user_id=None, parent_id=None):
        existing = self.db.query(Tag).filter_by(name=name, user_id=user_id).first()
        if existing:
            return existing
        tag = Tag(name=name, type=tag_type, user_id=user_id, parent_id=parent_id)
        self.db.add(tag)
        self.db.commit()
        return tag
```

### 3. Model 层

**路径**: `app/models/`（DTO） + `app/database.py`（ORM）

- **ORM 模型**定义在 `database.py`，使用 SQLAlchemy declarative，当前包含 13 张核心表
- **DTO 模型**使用 `@dataclass`，提供 `to_dict()` / `from_dict()` 序列化

### 4. Client 层

**路径**: `app/clients/`

- 封装第三方 API 的认证、调用、错误处理
- 统一返回格式，屏蔽各厂商差异
- 5 个客户端：阿里云 OCR、阿里云 OSS、百度 OCR、PaddleOCR、豆包 AI

### 5. Config 层

**路径**: `app/config/settings.py`

- `AppSettings` 数据类，从 `.env` 环境变量加载
- `from_env()` 类方法，自动读取所有配置项

---

## 认证与权限

| 维度 | 实现 |
|------|------|
| 用户登录 | `/api/auth/login` → 查 `users` 表，拒绝 role=admin |
| 管理员登录 | `/api/auth/admin/login` → 查 `admins` 表 |
| 密码重置 | 用户提交 `/api/auth/password-reset-request`，管理员审批 `/api/admin/password-reset-requests/*` |
| Token 隔离 | JWT claim 中 `role=user` / `role=admin`，互不通用 |
| 接口保护 | `@jwt_required()` 普通接口，`@admin_required` 管理接口 |

## 数据隔离

| 数据 | 策略 |
|------|------|
| 错题 | 所有查询按 `user_id` 过滤 |
| 标签 | `user_id=NULL` 系统只读，`user_id=<uid>` 用户私有 |
| 推荐权重 | `user_recommendation_weights` 表，每用户独立存储 |
| API 密钥 | `api_configs` 表，每用户独立管理 |

---

## 开发指南

### 新增功能的标准步骤

1. **定义 ORM 模型**（如需新表）→ `database.py` 新增类 + `database/init.sql.md` 或对应初始化 SQL 文档同步更新
2. **编写 Service** → `app/services/` 实现业务逻辑，构造函数接收 `db`
3. **编写 Controller** → `app/controllers/` 创建 Blueprint，定义路由
4. **注册 Blueprint** → `app/__init__.py` 的 `create_app()` 中注册
5. **编写测试** → `tests/test_xxx.py`，使用 `conftest.py` 提供的 fixture

### 代码规范

- 遵循 PEP 8，使用类型提示
- Service 层所有写操作包裹 `try/except`，异常时 `db.rollback()`
- Controller 返回统一的 `{"success": true/false, ...}` 格式
- 日期时间使用 `database.py` 中的 `utcnow()` 辅助函数（naive UTC）

### 单元测试

- pytest + SQLite 内存库，无需外部数据库
- 每条用例在独立事务中运行，结束自动回滚
- 种子数据通过 `conftest.py` fixture 注入

```bash
cd mistskebook
python -m pytest tests/ -v           # 运行全部测试
python -m pytest tests/test_auth_service.py -v  # 仅认证测试
```

---

## 部署建议

### 生产环境

```bash
# 使用 gunicorn 启动
gunicorn -w 4 -b 0.0.0.0:5000 "app:create_app()"
```

- Nginx 反向代理 + HTTPS
- 环境变量管理敏感配置（不提交 `.env` 到仓库）
- 前端 `npm run build` 后部署静态文件

### 开发环境

```bash
python run.py               # 后端 http://localhost:5000
cd frontend && npm run dev   # 前端 http://localhost:8080（代理到后端）
```
