# 智能错题本系统 - 完整项目解读指南

> 基于 **Vue 3 + Flask** 的智能错题本系统毕业设计项目全面解析

---

## 📖 目录导航

- [一、项目概览](#一项目概览)
- [二、整体技术架构](#二整体技术架构)
- [三、项目目录结构](#三项目目录结构)
- [四、请求处理流程（SCM 分层架构）](#四请求处理流程 scm-分层架构)
- [五、数据库设计](#五数据库设计)
- [六、前端架构](#六前端架构)
- [七、核心功能模块详解](#七核心功能模块详解)
- [八、认证与授权](#八认证与授权)
- [九、快速启动指南](#九快速启动指南)
- [十、模块拆分建议](#十模块拆分建议)
- [十一、学习路径建议](#十一学习路径建议)
- [十二、关键设计亮点](#十二关键设计亮点)
- [十三、调试技巧](#十三调试技巧)
- [总结](#总结)

---

## 一、项目概览

这是一个**前后端分离的智能错题本系统**，基于 **Vue 3 + Flask** 架构，集成了 OCR 识别、AI 题目分析、错题管理、知识图谱可视化等核心功能。

### 核心亮点

| 功能 | 说明 |
|------|------|
| **多引擎 OCR** | 支持 PaddleOCR、百度 OCR、阿里云 OCR 三种识别引擎 |
| **AI 题目分析** | 使用豆包大模型进行题目解析和文本优化 |
| **知识图谱** | 基于标签共现关系的力导向图可视化 |
| **个性化推荐** | 多维度加权评分 + 薄弱点推理引擎 |
| **完整学习闭环** | 录入→分析→练习→复习→追踪 |

### 技术栈总览

**前端技术栈**：

| 技术 | 版本 | 用途 |
|------|------|------|
| Vue 3 | ^3.4.0 | 核心框架 (Composition API) |
| Vite | ^5.0.8 | 构建工具 |
| Vue Router 4 | ^4.2.5 | 前端路由 |
| Pinia | ^2.1.7 | 状态管理 |
| Element Plus | ^2.4.4 | UI 组件库 |
| ECharts | ^6.0 | 图表与知识图谱可视化 |
| Axios | ^1.6.2 | HTTP 客户端 |
| Sass | ^1.97.3 | 样式预处理 |

**后端技术栈**：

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

## 二、整体技术架构

```
┌─────────────────────────────────────────────────────────┐
│                    用户浏览器                            │
│  (Vue 3 + Element Plus + ECharts + Pinia)              │
└──────────────────┬──────────────────────────────────────┘
                   │ HTTP/JSON (Axios)
                   │ JWT Token 鉴权
┌──────────────────▼──────────────────────────────────────┐
│              Flask 后端服务器                            │
│  ┌──────────────────────────────────────────────────┐  │
│  │  Controller 层 (10 个 Blueprint)                   │  │
│  │  - auth, mistake, tag, learning, recommendation  │  │
│  │  - ocr, question, config, admin, pages           │  │
│  └──────────────────┬───────────────────────────────┘  │
│                     │                                   │
│  ┌──────────────────▼───────────────────────────────┐  │
│  │  Service 层 (11 个服务类)                          │  │
│  │  - 所有业务逻辑、事务管理、异常处理               │  │
│  └──────────────────┬───────────────────────────────┘  │
│                     │                                   │
│  ┌──────────────────▼───────────────────────────────┐  │
│  │  Database 层 (SQLAlchemy ORM + MySQL)            │  │
│  │  - 13 张核心表，scoped_session 自动管理             │  │
│  └──────────────────┬───────────────────────────────┘  │
│                     │                                   │
│  ┌──────────────────▼───────────────────────────────┐  │
│  │  Client 层 (第三方 API 客户端)                      │  │
│  │  - 豆包 AI、PaddleOCR、百度 OCR、阿里云 OSS/OCR   │  │
│  └───────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

---

## 三、项目目录结构

### 后端目录 (`mistskebook/`)

```
mistskebook/
├── app/
│   ├── __init__.py              # Flask 应用工厂 (create_app)
│   ├── database.py              # ORM 模型 + scoped_session 管理
│   │
│   ├── controllers/             # 【控制层】10 个 Blueprint
│   │   ├── admin_controller.py     # 管理后台（用户管理、统计）
│   │   ├── auth_controller.py      # 用户注册/登录、管理员登录
│   │   ├── config_controller.py    # 系统配置、API 密钥管理
│   │   ├── learning_controller.py  # 学习进度、练习场次、复习计划
│   │   ├── mistake_controller.py   # 错题 CRUD、搜索、导出、统计
│   │   ├── ocr_controller.py       # OCR 识别（多引擎路由）
│   │   ├── pages_controller.py     # 静态页面路由
│   │   ├── question_controller.py  # AI 题目识别与分析
│   │   ├── recommendation_controller.py # 个性化推荐
│   │   └── tag_controller.py       # 标签 CRUD、树形结构、导入
│   │
│   ├── services/                # 【服务层】11 个服务类
│   │   ├── ai_optimizer.py         # AI 文本优化（豆包）
│   │   ├── auth_service.py         # 认证：注册、登录、密码管理
│   │   ├── config_service.py       # 系统配置、推荐权重配置
│   │   ├── inference_service.py    # 根因追溯、薄弱点推理
│   │   ├── knowledge_graph_service.py # 知识图谱构建
│   │   ├── learning_service.py     # 学习进度、练习场次
│   │   ├── mistake_service.py      # 错题 CRUD、统计分析
│   │   ├── ocr_service.py          # OCR 编排（Paddle→百度→阿里云）
│   │   ├── question_service.py     # AI 图片题目识别
│   │   ├── recommendation_service.py # 多维度加权推荐
│   │   └── tag_service.py          # 标签 CRUD、树形结构
│   │
│   ├── models/                  # 【DTO 模型】数据序列化
│   │   ├── ocr_result.py           # OCR 结果模型
│   │   └── question_result.py      # 题目识别结果模型
│   │
│   ├── clients/                 # 【客户端层】第三方 API 封装
│   │   ├── aliyun_ocr_client.py    # 阿里云 OCR
│   │   ├── aliyun_oss_client.py    # 阿里云 OSS 存储
│   │   ├── baidu_ocr_client.py     # 百度 OCR
│   │   ├── doubao_client.py        # 豆包 AI（火山引擎）
│   │   └── paddle_ocr_client.py    # PaddleOCR（AI Studio）
│   │
│   ├── config/
│   │   └── settings.py             # AppSettings（从 .env 加载）
│   │
│   └── utils/
│       └── image_utils.py          # 图片处理工具
│
├── tests/                       # 单元测试（10 个测试文件）
│   ├── conftest.py                 # Fixtures（SQLite 内存库）
│   └── test_*.py                   # 10 个测试文件
│
├── tools/                       # 开发/迁移脚本
├── templates/                     # HTML 模板
├── uploads/                       # 本地图片存储
│
├── run.py                         # 启动入口（推荐）
├── app.py                         # 兼容入口
└── requirements.txt
```

### 前端目录 (`frontend/`)

```
frontend/
├── src/
│   ├── api/                     # API 封装（Axios）
│   │   ├── admin.js                # 管理后台 API
│   │   ├── auth.js                 # 认证 API
│   │   ├── config.js               # 配置 API
│   │   ├── learning.js             # 学习 API
│   │   ├── mistake.js              # 错题 API
│   │   ├── ocr.js                  # OCR API
│   │   ├── recommendation.js       # 推荐 API
│   │   ├── tag.js                  # 标签 API
│   │   └── request.js              # Axios 实例配置
│   │
│   ├── components/              # 可复用组件
│   │   ├── mistake/
│   │   │   └── MistakeForm.vue     # 错题表单
│   │   ├── ocr/
│   │   │   ├── HomeOcrModule.vue   # 首页 OCR 模块
│   │   │   └── OcrUpload.vue       # OCR 上传组件
│   │   └── tag/
│   │       ├── TagForm.vue         # 标签表单
│   │       └── TagSelector.vue     # 标签选择器
│   │
│   ├── layouts/                 # 布局组件
│   │   ├── AdminLayout.vue         # 管理后台布局
│   │   └── MainLayout.vue          # 主应用布局
│   │
│   ├── router/
│   │   └── index.js               # Vue Router 配置
│   │
│   ├── store/
│   │   └── modules/
│   │       ├── auth.js             # 认证状态（Pinia）
│   │       ├── mistake.js          # 错题状态
│   │       └── tag.js              # 标签状态
│   │
│   ├── styles/
│   │   └── global.scss            # 全局样式
│   │
│   ├── views/                   # 页面级组件
│   │   ├── admin/
│   │   │   ├── AdminDashboard.vue  # 管理员仪表盘
│   │   │   ├── AdminLogin.vue      # 管理员登录
│   │   │   ├── AdminUsers.vue      # 用户管理
│   │   │   └── AdminUserDetail.vue # 用户详情
│   │   ├── settings/
│   │   │   ├── ApiSettings.vue     # API 密钥设置
│   │   │   ├── ProfileSettings.vue # 个人资料设置
│   │   │   └── SystemSettings.vue  # 系统设置
│   │   ├── Analysis.vue            # 数据分析
│   │   ├── Dashboard.vue           # 仪表盘
│   │   ├── KnowledgeGraph.vue      # 知识图谱
│   │   ├── Login.vue               # 用户登录
│   │   ├── Mistakes.vue            # 错题管理
│   │   ├── Practice.vue            # 练习模式
│   │   ├── PracticeHistory.vue     # 练习历史
│   │   ├── Register.vue            # 用户注册
│   │   ├── Settings.vue            # 设置页
│   │   └── Tags.vue                # 标签管理
│   │
│   ├── App.vue                  # 根组件
│   └── main.js                  # 入口文件
│
├── dist/                        # 构建产物
├── index.html                   # HTML 模板
├── package.json                 # 依赖配置
└── vite.config.js               # Vite 配置
```

---

## 四、请求处理流程（SCM 分层架构）

### 典型请求链路

```
用户操作
  ↓
[Vue Component] 调用 API
  ↓
[Axios] 发送 HTTP 请求（携带 JWT Token）
  ↓
[Flask Controller] 路由匹配、参数校验、JWT 鉴权
  ↓
[Service] 业务逻辑处理、事务管理
  ├─→ [Database] ORM 操作（增删改查）
  └─→ [Client] 第三方 API 调用（OCR/AI/OSS）
  ↓
[Controller] 构造 JSON 响应
  ↓
[Vue Component] 更新 UI / Pinia Store
```

### 代码示例

#### 1. Controller 层（[mistake_controller.py](mistskebook/app/controllers/mistake_controller.py)）

```python
@mistake_bp.route("/api/mistakes", methods=["GET"])
@jwt_required()
def get_mistakes():
    user_id = int(get_jwt_identity())
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    keyword = request.args.get("keyword")
    
    db = get_db()
    svc = MistakeService(db)
    result = svc.get_mistakes_by_user(user_id, page, per_page, keyword)
    
    return jsonify({
        "success": True,
        "mistakes": result["items"],
        "total": result["total"]
    })
```

#### 2. Service 层（[mistake_service.py](mistskebook/app/services/mistake_service.py)）

```python
class MistakeService:
    def __init__(self, db):
        self.db = db
    
    def get_mistakes_by_user(self, user_id, page=1, per_page=20, keyword=None):
        query = self.db.query(Mistake).filter_by(user_id=user_id)
        
        if keyword:
            query = query.filter(Mistake.question.like(f"%{keyword}%"))
        
        total = query.count()
        items = query.order_by(Mistake.created_at.desc())\
                    .offset((page-1)*per_page)\
                    .limit(per_page)\
                    .all()
        
        return {"items": [item.to_dict() for item in items], "total": total}
```

#### 3. 前端调用（[mistake.js](frontend/src/api/mistake.js)）

```javascript
export const mistakeApi = {
  async getMistakes(params = {}) {
    const response = await request.get('/api/mistakes', { params })
    return response.data
  }
}
```

#### 4. Vue 组件使用（[Mistakes.vue](frontend/src/views/Mistakes.vue)）

```vue
<script setup>
import { mistakeApi } from '@/api'
import { ref, onMounted } from 'vue'

const mistakes = ref([])

const loadMistakes = async () => {
  const result = await mistakeApi.getMistakes({ page: 1, per_page: 20 })
  mistakes.value = result.mistakes
}

onMounted(() => {
  loadMistakes()
})
</script>
```

---

## 五、数据库设计

### 核心表（13 张）

#### 1. 用户表 (`users`)

存储普通用户信息

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 用户 ID（主键） |
| username | VARCHAR(50) | 用户名（唯一） |
| email | VARCHAR(100) | 邮箱（唯一） |
| password_hash | VARCHAR(255) | 密码哈希 (bcrypt) |
| nickname | VARCHAR(50) | 昵称 |
| grade | VARCHAR(20) | 年级 |
| role | VARCHAR(20) | 角色（user） |
| is_active | BOOLEAN | 是否启用 |
| created_at | DATETIME | 注册时间 |
| updated_at | DATETIME | 更新时间 |

**索引**: `username`, `email`

#### 2. 管理员表 (`admins`)

**独立于用户表**，完全隔离

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 管理员 ID（主键） |
| username | VARCHAR(50) | 管理员账号（唯一） |
| password_hash | VARCHAR(255) | 密码哈希 (bcrypt) |
| is_active | BOOLEAN | 是否启用 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |

#### 3. 标签表 (`tags`)

支持树形层级结构（`parent_id` 自关联）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 标签 ID（主键） |
| name | VARCHAR(50) | 标签名称 |
| type | ENUM | 类型：knowledge_point/question_type/error_reason/custom |
| user_id | INT | 所属用户 ID（NULL=系统预设） |
| parent_id | INT | 父标签 ID（NULL=顶级标签） |
| created_at | DATETIME | 创建时间 |

**索引**: `user_id`, `parent_id`, `type`

#### 4. 标签关系表 (`tag_relationships`)

定义标签间的关系

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 关系 ID（主键） |
| source_tag_id | INT | 源标签 ID |
| target_tag_id | INT | 目标标签 ID |
| relationship_type | ENUM | 关系类型：prerequisite/confusable/related |
| weight | FLOAT | 关系强度 (0-1) |
| description | VARCHAR(200) | 关系说明 |
| created_at | DATETIME | 创建时间 |

#### 5. 错题表 (`mistakes`) ⭐核心表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 错题 ID（主键） |
| user_id | INT | 所属用户 |
| question | TEXT | 题目内容 |
| options | JSON | 选择题选项 {"A":"...", "B":"..."} |
| correct_answer | TEXT | 正确答案 |
| user_wrong_answer | TEXT | 用户错误答案 |
| analysis | TEXT | 题目解析 |
| question_type | ENUM | 题型：choice/fill_blank/translation/writing/other |
| difficulty | TINYINT | 难度 (1-5) |
| source | ENUM | 录入方式：ocr/manual |
| image_path | VARCHAR(500) | OCR 原始图片路径 |
| is_archived | BOOLEAN | 是否已归档 |
| is_deleted | BOOLEAN | 是否逻辑删除 |
| deleted_at | DATETIME | 逻辑删除时间 |
| created_at | DATETIME | 录入时间 |
| updated_at | DATETIME | 更新时间 |

**索引**: `user_id`, `question_type`, `difficulty`, `is_archived`, `is_deleted`

#### 6. 错题 - 标签关联表 (`mistake_tags`)

多对多关系中间表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 关联 ID（主键） |
| mistake_id | INT | 错题 ID |
| tag_id | INT | 标签 ID |

#### 7. 学习进度表 (`learning_progress`)

用户对每个标签的掌握度评分

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 主键 |
| user_id | INT | 用户 ID |
| tag_id | INT | 标签 ID |
| mastery_level | FLOAT | 掌握度 (0-100) |
| updated_at | DATETIME | 更新时间 |

#### 8. 学习记录表 (`learning_records`)

每次学习的具体记录

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 主键 |
| user_id | INT | 用户 ID |
| mistake_id | INT | 错题 ID |
| answer | TEXT | 本次作答 |
| is_correct | BOOLEAN | 是否答对 |
| time_spent | INT | 用时（秒） |
| session_id | INT | 关联练习场次 |
| attempted_at | DATETIME | 作答时间 |
| created_at | DATETIME | 创建时间 |

#### 9. 练习场次表 (`practice_sessions`)

每次练习生成一个场次记录

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 主键 |
| user_id | INT | 用户 ID |
| title | VARCHAR(100) | 场次标题 |
| practice_type | VARCHAR(20) | 练习类型 |
| total_count | INT | 题目数量 |
| correct_count | INT | 答对数 |
| total_time_spent | INT | 总用时 (秒) |
| status | VARCHAR(20) | 场次状态 |
| start_time | DATETIME | 开始时间 |
| end_time | DATETIME | 结束时间 |
| created_at | DATETIME | 创建时间 |

#### 10. API 配置表 (`api_configs`)

用户自定义 API 密钥

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 主键 |
| user_id | INT | 用户 ID |
| config_name | VARCHAR(100) | 配置名称 |
| provider_type | VARCHAR(20) | 服务类型 |
| provider | VARCHAR(50) | 服务商 |
| config_data | JSON/TEXT | 密钥与参数 |
| is_active | BOOLEAN | 是否启用 |
| is_enabled | BOOLEAN | 是否参与服务调用 |
| created_at | DATETIME | 创建时间 |

#### 11. 推荐权重表 (`user_recommendation_weights`)

用户级推荐算法权重配置

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 主键 |
| user_id | INT | 用户 ID |
| knowledge_frequency | FLOAT | 知识点频率权重 |
| error_severity | FLOAT | 错误严重度权重 |
| review_interval | FLOAT | 复习间隔权重 |
| question_repetition | FLOAT | 题型重复权重 |
| mastery_level | FLOAT | 掌握度权重 |
| updated_at | DATETIME | 更新时间 |

#### 12. 系统配置表 (`system_config`)

全局系统参数

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 主键 |
| config_key | VARCHAR(100) | 配置键 |
| config_value | TEXT | 配置值 |
| description | VARCHAR(255) | 配置说明 |
| created_at | DATETIME | 创建时间 |

#### 13. 密码重置申请表 (`password_reset_requests`)

密码找回审批流。

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 主键 |
| user_id | INT | 关联用户 |
| account | VARCHAR(100) | 提交时账号 |
| reason | TEXT | 申请原因 |
| status | VARCHAR(20) | 申请状态 |
| review_note | TEXT | 审批备注 |
| reviewed_by | INT | 审批管理员 |
| reviewed_at | DATETIME | 审批时间 |
| created_at | DATETIME | 创建时间 |

### 表关系图

```
users (1) ─────────────< (N) mistakes
  │                           │
  │                           │ (N)
  │                           ↓
  │                     mistake_tags
  │                           │ (N)
  │                           │
  ↓                           ↓
tags (1) ─────────────< (N) tag_relationships
  │
  │ (1)
  │
learning_progress
```

---

## 六、前端架构

### 1. 技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| Vue 3 | ^3.4.0 | 核心框架 (Composition API) |
| Vite | ^5.0.8 | 构建工具 |
| Pinia | ^2.1.7 | 状态管理 |
| Vue Router | ^4.2.5 | 路由管理 |
| Element Plus | ^2.4.4 | UI 组件库 |
| ECharts | ^6.0 | 图表库 |
| Axios | ^1.6.2 | HTTP 客户端 |
| Sass | ^1.97.3 | 样式预处理 |

### 2. 路由结构

```javascript
// 公开路由
/login          → Login.vue
/register       → Register.vue
/admin/login    → AdminLogin.vue

// 管理后台（需要 admin 权限）
/admin
  ├─ /dashboard      → AdminDashboard.vue
  ├─ /users          → AdminUsers.vue
  └─ /users/:id      → AdminUserDetail.vue

// 主应用（需要登录）
/
  ├─ /dashboard          → Dashboard.vue
  ├─ /analysis           → Analysis.vue
  ├─ /mistakes           → Mistakes.vue
  ├─ /tags               → Tags.vue
  ├─ /practice           → Practice.vue
  ├─ /practice-history   → PracticeHistory.vue
  ├─ /knowledge-graph    → KnowledgeGraph.vue
  ├─ /settings           → Settings.vue
  └─ ...
```

### 3. 状态管理（Pinia）

#### Auth Store

```javascript
// frontend/src/store/modules/auth.js
export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem('auth_token') || null,
    user: null,
    isAuthenticated: false,
    role: localStorage.getItem('auth_role') || null
  }),

  getters: {
    username: (state) => state.user?.username || '',
    nickname: (state) => state.user?.nickname || '',
    isAdmin: (state) => state.role === 'admin'
  },

  actions: {
    async login(username, password) {
      const response = await authApi.login({ username, password })
      if (response.success) {
        this.token = response.access_token
        this.user = response.user
        this.role = response.user?.role || 'user'
        this.isAuthenticated = true
        localStorage.setItem('auth_token', this.token)
        localStorage.setItem('auth_role', this.role)
      }
    },

    async logout() {
      try { await authApi.logout() } catch { /* ignore */ }
      this.token = null
      this.user = null
      this.role = null
      this.isAuthenticated = false
      localStorage.removeItem('auth_token')
      localStorage.removeItem('auth_role')
    }
  }
})
```

#### Mistake Store

```javascript
// frontend/src/store/modules/mistake.js
export const useMistakeStore = defineStore('mistake', {
  state: () => ({
    currentMistake: null,
    mistakes: [],
    filters: {
      page: 1,
      perPage: 20,
      keyword: '',
      tagIds: []
    }
  }),

  actions: {
    async fetchMistakes() {
      const result = await mistakeApi.getMistakes(this.filters)
      this.mistakes = result.mistakes
    },

    async addMistake(data) {
      const result = await mistakeApi.createMistake(data)
      this.mistakes.push(result.mistake)
    },

    async updateMistake(id, data) {
      await mistakeApi.updateMistake(id, data)
      const index = this.mistakes.findIndex(m => m.id === id)
      if (index !== -1) {
        this.mistakes[index] = { ...this.mistakes[index], ...data }
      }
    },

    async deleteMistake(id) {
      await mistakeApi.deleteMistake(id)
      this.mistakes = this.mistakes.filter(m => m.id !== id)
    }
  }
})
```

#### Tag Store

```javascript
// frontend/src/store/modules/tag.js
export const useTagStore = defineStore('tag', {
  state: () => ({
    tags: [],
    treeTags: [],
    selectedTags: []
  }),

  actions: {
    async fetchTags() {
      const result = await tagApi.getTags()
      this.tags = result.tags
      this.treeTags = this.buildTree(result.tags)
    },

    async createTag(data) {
      await tagApi.createTag(data)
      await this.fetchTags()
    },

    async deleteTag(id) {
      await tagApi.deleteTag(id)
      await this.fetchTags()
    },

    buildTree(tags) {
      // 构建树形结构
      const map = {}
      const roots = []
      tags.forEach(tag => {
        map[tag.id] = { ...tag, children: [] }
      })
      tags.forEach(tag => {
        if (tag.parent_id) {
          map[tag.parent_id].children.push(map[tag.id])
        } else {
          roots.push(map[tag.id])
        }
      })
      return roots
    }
  }
})
```

### 4. 组件分层

```
Layouts (布局层)
  ├─ MainLayout.vue      # 主应用布局（侧边栏 + 顶栏 + 内容区）
  └─ AdminLayout.vue     # 管理后台布局

Views (页面层)
  ├─ Dashboard.vue       # 仪表盘
  ├─ Mistakes.vue        # 错题列表页
  ├─ Practice.vue        # 练习模式
  ├─ KnowledgeGraph.vue  # 知识图谱
  └─ ...

Components (组件层)
  ├─ mistake/
  │   └── MistakeForm.vue    # 错题表单（可复用）
  ├─ ocr/
  │   ├── OcrUpload.vue      # OCR 上传组件
  │   └── HomeOcrModule.vue  # 首页 OCR 模块
  └── tag/
      ├── TagForm.vue        # 标签表单
      └── TagSelector.vue    # 标签选择器
```

---

## 七、核心功能模块详解

### 1. OCR 识别模块

**功能流程**:

```
用户上传题目图片
  ↓
OcrController 接收请求
  ↓
OcrService 编排识别引擎（Paddle→百度→阿里云）
  ↓
PaddleOcrClient / BaiduOcrClient / AliyunOcrClient
  ↓
返回识别文本
  ↓
AI 题目分析（可选）
```

**关键文件**:

- Controller: `mistskebook/app/controllers/ocr_controller.py`
- Service: `mistskebook/app/services/ocr_service.py`
- Clients: 
  - `mistskebook/app/clients/paddle_ocr_client.py`
  - `mistskebook/app/clients/baidu_ocr_client.py`
  - `mistskebook/app/clients/aliyun_ocr_client.py`

**核心代码**（ocr_service.py）:

```python
class OcrService:
    def __init__(self, db, user_id=None):
        self.db = db
        self.user_id = user_id
    
    def recognize_image(self, image_path):
        # 按优先级尝试不同 OCR 引擎
        try:
            # 1. 优先使用 PaddleOCR (AI Studio)
            client = PaddleOcrClient(self.get_paddle_config())
            return client.recognize(image_path)
        except Exception as e:
            try:
                # 2. 降级到百度 OCR
                client = BaiduOcrClient(self.get_baidu_config())
                return client.recognize(image_path)
            except Exception:
                # 3. 最后尝试阿里云 OCR
                client = AliyunOcrClient(self.get_aliyun_config())
                return client.recognize(image_path)
```

### 2. AI 题目分析模块

**功能**:

- 图片题目识别（豆包 Vision 模型）
- 文本纠错优化
- 题目解析生成

**关键文件**:

- Controller: `mistskebook/app/controllers/question_controller.py`
- Service: 
  - `mistskebook/app/services/question_service.py`
  - `mistskebook/app/services/ai_optimizer.py`
- Client: `mistskebook/app/clients/doubao_client.py`

**核心代码**（question_service.py）:

```python
class QuestionService:
    def __init__(self, db, user_id=None):
        self.db = db
        self.user_id = user_id
    
    def analyze_question_image(self, image_path):
        client = DoubaoClient(self.get_doubao_config())
        
        # 使用豆包 Vision 模型识别图片题目
        result = client.vision_recognize(
            image_path=image_path,
            prompt="请识别这张图片中的题目内容，包括题干、选项、答案和解析"
        )
        
        # 解析返回结果
        return QuestionResult(
            question=result.get('question'),
            options=result.get('options'),
            correct_answer=result.get('answer'),
            analysis=result.get('analysis')
        )
```

### 3. 错题管理模块

**功能**:

- CRUD 操作
- 关键词搜索
- 标签关联
- 归档/导出
- 统计分析

**关键文件**:

- Controller: `mistskebook/app/controllers/mistake_controller.py`
- Service: `mistskebook/app/services/mistake_service.py`

**核心接口**:

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/mistakes` | GET | 获取错题列表（支持分页、搜索） |
| `/api/mistakes` | POST | 创建错题 |
| `/api/mistakes/:id` | GET | 获取错题详情 |
| `/api/mistakes/:id` | PUT | 更新错题 |
| `/api/mistakes/:id` | DELETE | 逻辑删除错题 |
| `/api/mistakes/:id/archive` | POST | 归档错题 |
| `/api/mistakes/export` | GET | 导出错题 |
| `/api/mistakes/import` | POST | 导入错题 |

### 4. 标签系统

**特性**:

- 树形层级结构（`parent_id` 自关联）
- 四种类型：知识点、题型、错因、自定义
- 系统标签（全局共享）vs 用户标签（个人私有）
- 标签关系：先修、易混淆、关联

**关键文件**:

- Controller: `mistskebook/app/controllers/tag_controller.py`
- Service: `mistskebook/app/services/tag_service.py`

**核心代码**（tag_service.py）:

```python
class TagService:
    def create_tag(self, name, tag_type, user_id=None, parent_id=None):
        # 检查是否已存在
        existing = self.db.query(Tag).filter_by(
            name=name, 
            user_id=user_id
        ).first()
        if existing:
            return existing
        
        # 创建新标签
        tag = Tag(
            name=name,
            type=tag_type,
            user_id=user_id,
            parent_id=parent_id
        )
        self.db.add(tag)
        self.db.commit()
        return tag
    
    def get_tree_tags(self, user_id=None):
        # 获取系统标签 + 用户自定义标签
        query = self.db.query(Tag).filter(
            or_(
                Tag.user_id.is_(None),
                Tag.user_id == user_id
            )
        )
        tags = query.all()
        
        # 构建树形结构
        return self.build_tree(tags)
```

### 5. 知识图谱

**实现**:

- 基于标签共现关系构建图结构
- 力导向图可视化（ECharts）
- 节点显示掌握度
- 支持点击筛选

**关键文件**:

- Service: `mistskebook/app/services/knowledge_graph_service.py`
- View: `frontend/src/views/KnowledgeGraph.vue`

**核心代码**（knowledge_graph_service.py）:

```python
class KnowledgeGraphService:
    def __init__(self, db, user_id):
        self.db = db
        self.user_id = user_id
    
    def build_graph(self):
        # 查询用户的所有错题及其标签
        mistakes = self.db.query(Mistake).filter_by(
            user_id=self.user_id
        ).all()
        
        # 统计标签共现关系
        tag_cooccurrence = defaultdict(int)
        for mistake in mistakes:
            tag_ids = [mt.tag_id for mt in mistake.tags]
            for i in range(len(tag_ids)):
                for j in range(i+1, len(tag_ids)):
                    key = (min(tag_ids[i], tag_ids[j]), 
                           max(tag_ids[i], tag_ids[j]))
                    tag_cooccurrence[key] += 1
        
        # 构建 ECharts 图数据
        nodes = self.build_nodes()
        links = self.build_links(tag_cooccurrence)
        
        return {"nodes": nodes, "links": links}
```

### 6. 个性化推荐

**算法**:

- 多维度加权评分
- 薄弱点推理引擎
- 用户级权重配置
- 根因追溯

**关键文件**:

- Service: 
  - `mistskebook/app/services/recommendation_service.py`
  - `mistskebook/app/services/inference_service.py`
- Controller: `mistskebook/app/controllers/recommendation_controller.py`

**核心代码**（recommendation_service.py）:

```python
class RecommendationService:
    def __init__(self, db, user_id):
        self.db = db
        self.user_id = user_id
    
    def recommend(self, limit=10):
        # 获取用户权重配置
        weights = self.get_user_weights()
        
        # 获取未归档错题
        mistakes = self.db.query(Mistake).filter_by(
            user_id=self.user_id,
            is_archived=False
        ).all()
        
        # 多维度评分
        scored = []
        for mistake in mistakes:
            score = (
                self.difficulty_score(mistake) * weights.difficulty_weight +
                self.mastery_score(mistake) * weights.mastery_weight +
                self.frequency_score(mistake) * weights.frequency_weight
            )
            scored.append((mistake, score))
        
        # 按评分排序
        scored.sort(key=lambda x: x[1], reverse=True)
        
        return [m[0] for m in scored[:limit]]
```

### 7. 学习追踪

**功能**:

- 学习记录保存
- 掌握度评分更新
- 间隔重复复习计划
- 练习场次记录

**关键文件**:

- Service: `mistskebook/app/services/learning_service.py`
- Controller: `mistskebook/app/controllers/learning_controller.py`

**核心接口**:

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/learning/progress` | GET | 获取学习进度 |
| `/api/learning/records` | GET | 获取学习记录 |
| `/api/learning/record` | POST | 创建学习记录 |
| `/api/learning/sessions` | GET | 获取练习场次列表 |
| `/api/learning/sessions/:id` | GET | 获取练习详情 |

### 8. 管理后台

**功能**:

- 用户管理（CRUD、停用）
- 系统统计（用户数、错题数、活跃度）
- 用户详情审查（查看具体错题）

**关键文件**:

- Controller: `mistskebook/app/controllers/admin_controller.py`
- Views: `frontend/src/views/admin/` 目录下 4 个组件

**核心接口**:

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/admin/users` | GET | 获取用户列表 |
| `/api/admin/users/:id/details` | GET | 获取用户详情 |
| `/api/admin/users/:id` | PUT | 更新用户信息 |
| `/api/admin/users/:id/status` | PATCH | 激活/停用用户 |
| `/api/admin/system-stats` | GET | 获取系统统计 |
| `/api/admin/password-reset-requests` | GET | 获取密码重置申请 |

---

## 八、认证与授权

### JWT Token 机制

#### 用户 Token

| 属性 | 说明 |
|------|------|
| 获取路径 | `/api/auth/login` |
| 有效期 | 默认 7 天 |
| 存储位置 | `localStorage.auth_token` |
| 角色标识 | `role: 'user'` |

#### 管理员 Token

| 属性 | 说明 |
|------|------|
| 获取路径 | `/api/auth/admin/login` |
| 有效期 | 默认 7 天 |
| 存储位置 | `localStorage.auth_token`（覆盖用户 token） |
| 角色标识 | `role: 'admin'` |

### 权限控制

#### 后端（Controller 层）

```python
# 需要登录
@auth_bp.route("/api/auth/profile")
@jwt_required()
def get_profile():
    user_id = int(get_jwt_identity())
    # ...

# 需要管理员权限
@admin_bp.route("/api/admin/users")
@admin_required()
def get_users():
    # ...
```

#### 前端（Router 守卫）

```javascript
// frontend/src/router/index.js
router.beforeEach((to, from, next) => {
  const auth = useAuthStore()
  
  if (to.meta.requiresAuth && !auth.isAuthenticated) {
    next('/login')
  } else if (to.meta.requiresAdmin && !auth.isAdmin) {
    next('/dashboard')
  } else {
    next()
  }
})
```

#### 前端（API 请求拦截器）

```javascript
// frontend/src/api/request.js
import axios from 'axios'

const request = axios.create({
  baseURL: 'http://localhost:5000',
  timeout: 10000
})

// 请求拦截器：自动添加 Token
request.interceptors.request.use(config => {
  const token = localStorage.getItem('auth_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// 响应拦截器：处理 401 错误
request.interceptors.response.use(
  response => response,
  error => {
    if (error.response?.status === 401) {
      localStorage.removeItem('auth_token')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)
```

---

## 九、快速启动指南

### 后端启动

```bash
# 1. 进入后端目录
cd mistskebook

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置环境变量
# 手动创建 .env 并填写配置

# 编辑 .env 文件，配置数据库连接等
# DB_HOST=localhost
# DB_USER=root
# DB_PASSWORD=your_password
# DB_NAME=mistake_book

# 4. 初始化数据库
cd ..
python init_db.py

# 5. 启动服务
cd mistskebook
python run.py
```

**访问**: http://localhost:5000

### 前端启动

```bash
# 1. 进入前端目录
cd frontend

# 2. 安装依赖
npm install

# 3. 启动开发服务器
npm run dev
```

**访问**: http://localhost:5173

### 数据库初始化

```bash
# 方法 1：使用初始化脚本
python init_db.py

# 方法 2：手动执行 SQL
mysql -u root -p < database/init.sql.md
mysql -u root -p < database/insert_test_data.sql.md
```

### 环境变量配置

`.env` 文件配置示例：

```ini
# 数据库配置
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=mistake_book

# JWT 配置
JWT_SECRET=your-secret-key-here
JWT_EXPIRATION=604800

# 上传配置
UPLOAD_FOLDER=uploads
MAX_CONTENT_LENGTH=16777216

# 豆包 AI 配置
DOUBAO_API_KEY=your-api-key
DOUBAO_API_SECRET=your-api-secret
DOUBAO_ENDPOINT=https://ark.cn-beijing.volces.com/api/v3

# PaddleOCR 配置
PADDLE_AI_STUDIO_TOKEN=your-token
```

---

## 十、模块拆分建议

### 按功能模块拆分

#### 模块 1: 用户认证模块

**文件**:
- 后端：`auth_controller.py`, `auth_service.py`
- 前端：`Login.vue`, `Register.vue`, `auth.js` (API & Store)

**数据库**: `users`, `admins`

**功能**:
- 用户注册
- 用户登录
- 管理员登录
- JWT 鉴权
- 密码管理
- 密码重置申请

**核心接口**:
- `POST /api/auth/register`
- `POST /api/auth/login`
- `POST /api/auth/admin/login`
- `POST /api/auth/logout`
- `GET /api/auth/profile`

---

#### 模块 2: 错题核心模块

**文件**:
- 后端：`mistake_controller.py`, `mistake_service.py`
- 前端：`Mistakes.vue`, `MistakeForm.vue`, `mistake.js` (API & Store)

**数据库**: `mistakes`, `mistake_tags`

**功能**:
- 错题创建（手动/OCR）
- 错题列表（分页、搜索）
- 错题详情
- 错题更新
- 错题逻辑删除
- 错题归档
- 错题导出
- 错题导入

**核心接口**:
- `GET /api/mistakes`
- `POST /api/mistakes`
- `GET /api/mistakes/:id`
- `PUT /api/mistakes/:id`
- `DELETE /api/mistakes/:id`
- `POST /api/mistakes/:id/archive`
- `GET /api/mistakes/export`

---

#### 模块 3: 标签系统模块

**文件**:
- 后端：`tag_controller.py`, `tag_service.py`
- 前端：`Tags.vue`, `TagForm.vue`, `TagSelector.vue`, `tag.js` (API & Store)

**数据库**: `tags`, `tag_relationships`

**功能**:
- 标签创建
- 标签树形展示
- 标签更新
- 标签删除
- 标签关联（错题 - 标签）
- 标签关系管理（先修/易混淆/关联）

**核心接口**:
- `GET /api/tags`
- `GET /api/tags/tree`
- `POST /api/tags`
- `PUT /api/tags/:id`
- `DELETE /api/tags/:id`
- `POST /api/tags/import`

---

#### 模块 4: OCR 与 AI 模块

**文件**:
- 后端：
  - Controllers: `ocr_controller.py`, `question_controller.py`
  - Services: `ocr_service.py`, `question_service.py`, `ai_optimizer.py`
  - Clients: 所有 OCR 和 AI 客户端
- 前端：`OcrUpload.vue`, `HomeOcrModule.vue`, `ocr.js`

**数据库**: 无（调用第三方 API）

**功能**:
- 图片上传
- OCR 识别（多引擎）
- 题目分析（AI）
- 文本优化

**核心接口**:
- `POST /api/ocr/full`
- `POST /api/ocr/with-ai`
- `POST /api/analyze-question`

---

#### 模块 5: 学习追踪模块

**文件**:
- 后端：`learning_controller.py`, `learning_service.py`
- 前端：`PracticeHistory.vue`, `learning.js`

**数据库**: `learning_progress`, `learning_records`, `practice_sessions`

**功能**:
- 学习进度查询
- 学习记录创建
- 练习场次记录
- 练习历史查看
- 复习计划生成

**核心接口**:
- `GET /api/learning/progress`
- `GET /api/learning/records`
- `POST /api/learning/records`
- `GET /api/learning/sessions`
- `GET /api/learning/sessions/:id`

---

#### 模块 6: 推荐与知识图谱模块

**文件**:
- 后端：
  - Services: `recommendation_service.py`, `inference_service.py`, `knowledge_graph_service.py`
  - Controllers: `recommendation_controller.py`
- 前端：`KnowledgeGraph.vue`, `recommendation.js`

**数据库**: `user_recommendation_weights`

**功能**:
- 个性化推荐
- 薄弱点推理
- 知识图谱构建
- 图谱可视化

**核心接口**:
- `GET /api/recommendations`
- `GET /api/recommendations/weakness`
- `GET /api/knowledge-graph`
- `POST /api/configs/recommendation/weights`

---

#### 模块 7: 系统配置模块

**文件**:
- 后端：`config_controller.py`, `config_service.py`
- 前端：`Settings.vue`, `ApiSettings.vue`, `ProfileSettings.vue`, `SystemSettings.vue`, `config.js`

**数据库**: `api_configs`, `system_config`

**功能**:
- API 密钥管理
- 个人资料设置
- 推荐权重配置
- 系统参数管理

**核心接口**:
- `GET /api/configs/api`
- `POST /api/configs/api`
- `GET /api/configs/recommendation/weights`
- `POST /api/configs/recommendation/weights`

---

#### 模块 8: 管理后台模块

**文件**:
- 后端：`admin_controller.py`
- 前端：`AdminLayout.vue`, `AdminDashboard.vue`, `AdminLogin.vue`, `AdminUsers.vue`, `AdminUserDetail.vue`, `admin.js`

**数据库**: 所有表（只读/统计）

**功能**:
- 管理员登录
- 用户管理（CRUD、停用）
- 系统统计
- 用户详情审查

**核心接口**:
- `POST /api/auth/admin/login`
- `GET /api/admin/users`
- `GET /api/admin/users/:id`
- `PUT /api/admin/users/:id`
- `PATCH /api/admin/users/:id/status`
- `GET /api/admin/system-stats`

---

## 十一、学习路径建议

### 第一阶段：理解基础架构（1-2 天）

**目标**: 理解项目整体结构和技术栈

**任务**:
1. ✅ 阅读 `README.md` 和 `docs/ARCHITECTURE.md`
2. ✅ 理解 SCM 分层架构（Controller-Service-Model）
3. ✅ 跑通前后端启动流程
4. ✅ 查看数据库表结构（`database/init.sql.md`）
5. ✅ 理解 JWT 认证流程

**产出**:
- 能够成功启动前后端项目
- 能够描述请求处理流程
- 能够说出 13 张核心表的作用

---

### 第二阶段：核心功能攻关（3-4 天）

**目标**: 掌握核心业务模块

#### Day 1-2: 错题管理模块
1. 阅读 `mistake_controller.py` 和 `mistake_service.py`
2. 理解 CRUD 操作实现
3. 查看前端 `Mistakes.vue` 和 `MistakeForm.vue`
4. 跑通错题增删改查流程

#### Day 3: 标签系统模块
1. 阅读 `tag_controller.py` 和 `tag_service.py`
2. 理解树形标签结构设计（`parent_id` 自关联）
3. 理解系统标签 vs 用户标签隔离
4. 查看前端 `Tags.vue` 和 `TagSelector.vue`

#### Day 4: 认证系统模块
1. 阅读 `auth_controller.py` 和 `auth_service.py`
2. 理解密码哈希（bcrypt）实现
3. 理解 JWT Token 生成和验证
4. 理解用户/管理员隔离设计
5. 理解密码重置申请与审批流

**产出**:
- 能够独立完成错题和标签的 CRUD 开发
- 能够解释树形标签的实现原理
- 能够描述 JWT 认证流程

---

### 第三阶段：高级功能深入（4-5 天）

#### Day 1-2: OCR 集成
1. 阅读 `ocr_service.py` 理解多引擎路由
2. 查看 3 个 OCR Client 实现
3. 理解降级策略（Paddle→百度→阿里云）
4. 测试 OCR 识别功能

#### Day 3: AI 题目分析
1. 阅读 `question_service.py` 和 `ai_optimizer.py`
2. 理解豆包 Vision 模型调用
3. 查看 `doubao_client.py` SDK 封装
4. 测试题目分析功能

#### Day 4: 知识图谱
1. 阅读 `knowledge_graph_service.py`
2. 理解标签共现关系计算
3. 查看前端 `KnowledgeGraph.vue` ECharts 配置
4. 理解力导向图可视化

#### Day 5: 推荐系统
1. 阅读 `recommendation_service.py` 和 `inference_service.py`
2. 理解多维度加权评分算法
3. 理解薄弱点推理逻辑
4. 测试个性化推荐功能

**产出**:
- 能够解释 OCR 多引擎路由机制
- 能够描述 AI 题目分析流程
- 能够说明知识图谱构建算法
- 能够解释推荐算法原理

---

### 第四阶段：全链路优化（2-3 天）

#### Day 1: 测试用例学习
1. 阅读 `tests/conftest.py` 理解测试 fixtures
2. 查看 10 个测试文件
3. 运行测试：`pytest mistskebook/tests -v`
4. 学习测试编写规范

#### Day 2: Session 管理机制
1. 阅读 `database.py` 理解 scoped_session
2. 理解 `teardown_appcontext` 自动清理
3. 理解连接池配置（`pool_size`, `max_overflow`）
4. 查看 `app.teardown_appcontext(shutdown_session)`

#### Day 3: 开发工具脚本
1. 查看 `tools/` 目录下脚本
2. 理解迁移脚本用途
3. 学习调试工具使用
4. 理解种子数据生成

**产出**:
- 能够编写单元测试
- 能够解释 Session 管理机制
- 能够使用开发工具脚本

---

## 十二、关键设计亮点

### 1. Session 自动管理

**问题**: 传统 Flask-SQLAlchemy 需要手动管理 Session，容易忘记关闭导致连接泄漏

**解决方案**:

```python
# mistskebook/app/database.py
_session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
SessionLocal = scoped_session(_session_factory)

def shutdown_session(exception=None):
    """请求结束时移除 scoped_session，归还连接到连接池"""
    SessionLocal.remove()

# mistskebook/app/__init__.py
app.teardown_appcontext(shutdown_session)
```

**优势**:
- 每个请求自动清理 Session
- 连接自动归还到连接池
- 避免连接泄漏
- 线程安全（scoped_session）

---

### 2. 依赖注入模式

**问题**: Service 层直接创建 Session，难以测试

**解决方案**:

```python
# Service 通过构造函数接收 db Session
class MistakeService:
    def __init__(self, db):
        self.db = db
    
    def get_mistakes(self, user_id):
        return self.db.query(Mistake).filter_by(user_id=user_id).all()

# Controller 注入依赖
@mistake_bp.route("/api/mistakes")
def get_mistakes():
    db = get_db()
    svc = MistakeService(db)
    return jsonify(svc.get_mistakes(user_id))
```

**优势**:
- 解耦 Service 和数据库
- 易于单元测试（可注入 Mock Session）
- 符合单一职责原则

---

### 3. 事务封装

**问题**: 多个数据库操作需要保证原子性

**解决方案**:

```python
class TagService:
    def create_tag_with_relationships(self, name, tag_type, relationships):
        try:
            # 1. 创建标签
            tag = Tag(name=name, type=tag_type)
            self.db.add(tag)
            self.db.flush()  # 获取 tag.id
            
            # 2. 创建关系
            for rel in relationships:
                relationship = TagRelationship(
                    source_tag_id=tag.id,
                    target_tag_id=rel['target_id'],
                    relationship_type=rel['type']
                )
                self.db.add(relationship)
            
            # 3. 提交事务
            self.db.commit()
            return tag
            
        except Exception as e:
            # 4. 异常回滚
            self.db.rollback()
            raise
```

**优势**:
- 保证数据一致性
- 自动回滚机制
- 异常信息保留

---

### 4. 用户/管理员隔离

**问题**: 用户和管理员混在同一张表，权限管理复杂

**解决方案**:

```sql
-- 独立的用户表
CREATE TABLE users (
    id INT PRIMARY KEY,
    username VARCHAR(50),
    role VARCHAR(20) DEFAULT 'user'
);

-- 独立的管理员表
CREATE TABLE admins (
    id INT PRIMARY KEY,
    username VARCHAR(50),
    is_active BOOLEAN
);
```

```python
# 独立的登录接口
@auth_bp.route("/login")  # 用户登录
@auth_bp.route("/admin/login")  # 管理员登录

# 独立的 Token 验证
@jwt_required()  # 用户接口
@admin_required()  # 管理员接口
```

**优势**:
- 数据完全隔离
- 权限控制清晰
- 安全性更高

---

### 5. 标签系统设计

**问题**: 标签类型单一，无法表达复杂关系

**解决方案**:

```python
# 1. 树形层级结构（parent_id 自关联）
class Tag(Base):
    parent_id = Column(Integer, ForeignKey("tags.id"))
    parent = relationship("Tag", remote_side=[id], backref="children")

# 2. 系统/用户标签隔离（user_id=NULL 表示系统标签）
class Tag(Base):
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    # user_id=NULL → 系统预设标签（全局共享）
    # user_id=123 → 用户自定义标签（个人私有）

# 3. 标签关系网络
class TagRelationship(Base):
    relationship_type = Column(String(20))  # prerequisite/confusable/related
    weight = Column(Float, default=1.0)  # 关系强度
```

**优势**:
- 支持无限层级
- 系统标签全局共享
- 可表达复杂关系（先修、易混淆、关联）

---

### 6. 多 OCR 引擎路由

**问题**: 单一 OCR 服务不稳定，需要降级方案

**解决方案**:

```python
class OcrService:
    def recognize_image(self, image_path):
        # 按优先级尝试不同 OCR 引擎
        try:
            # 1. 优先使用 PaddleOCR (AI Studio)
            client = PaddleOcrClient(self.get_paddle_config())
            return client.recognize(image_path)
        except Exception as e:
            logger.warning(f"PaddleOCR failed: {e}")
            
            try:
                # 2. 降级到百度 OCR
                client = BaiduOcrClient(self.get_baidu_config())
                return client.recognize(image_path)
            except Exception as e:
                logger.warning(f"Baidu OCR failed: {e}")
                
                # 3. 最后尝试阿里云 OCR
                client = AliyunOcrClient(self.get_aliyun_config())
                return client.recognize(image_path)
```

**优势**:
- 高可用性
- 自动降级
- 用户可配置优先级

---

## 十三、调试技巧

### 后端调试

#### 1. 查看 API 状态

```bash
cd mistskebook/tools
python check_api_status.py
```

**输出示例**:
```
API 状态检查报告
================
✓ PaddleOCR: 可用
✓ 百度 OCR: 可用
✗ 阿里云 OCR: API Key 未配置
✓ 豆包 AI: 可用
```

---

#### 2. 测试认证服务

```bash
cd mistskebook/tools
python test_auth_service.py
```

**功能**:
- 测试用户注册
- 测试用户登录
- 测试管理员登录
- 测试 JWT Token 验证

---

#### 3. 检查数据库

```bash
cd mistskebook/tools
python check_db.py
```

**功能**:
- 检查数据库连接
- 检查表结构
- 检查外键关系
- 检查索引

---

#### 4. 运行单元测试

```bash
# 运行所有测试
pytest mistskebook/tests -v

# 运行特定测试文件
pytest mistskebook/tests/test_mistake_service.py -v

# 运行特定测试用例
pytest mistskebook/tests/test_mistake_service.py::test_get_mistakes_by_user -v

# 显示覆盖率
pytest mistskebook/tests --cov=mistskebook/app --cov-report=html
```

---

### 前端调试

#### 1. 开发模式（热重载）

```bash
cd frontend
npm run dev
```

**特性**:
- 代码修改自动刷新
- 保留应用状态
- 快速 HMR

---

#### 2. 构建产物预览

```bash
cd frontend

# 1. 构建
npm run build

# 2. 预览
npm run preview
```

**用途**:
- 验证生产构建
- 检查路由配置
- 测试静态资源加载

---

#### 3. Vue DevTools

安装浏览器扩展：
- Chrome: [Vue.js devtools](https://chrome.google.com/webstore/detail/vuejs-devtools/nhdogjmejiglipccpnnnanhbledajbpd)
- Firefox: [Vue.js devtools](https://addons.mozilla.org/en-US/firefox/addon/vue-js-devtools/)

**功能**:
- 查看组件树
- 检查 Pinia Store 状态
- 查看事件追踪
- 性能分析

---

#### 4. 网络请求调试

**Chrome DevTools → Network 面板**:

1. 筛选 XHR 请求
2. 查看请求头（Authorization Token）
3. 查看请求参数
4. 查看响应数据
5. 查看响应时间

---

### 常见问题排查

#### 问题 1: 数据库连接失败

**排查步骤**:
```bash
# 1. 检查 MySQL 服务
net start | findstr MySQL

# 2. 检查数据库连接
cd mistskebook/tools
python check_db.py

# 3. 检查 .env 配置
cat mistskebook/.env | grep DB_

# 4. 测试数据库连接
mysql -u root -p
USE mistake_book;
```

---

#### 问题 2: JWT Token 无效

**排查步骤**:
1. 检查 Token 是否过期（默认 7 天）
2. 检查 Token 格式（`Bearer <token>`）
3. 检查 JWT_SECRET 是否一致
4. 查看后端日志（Token 验证错误信息）

**代码调试**:
```python
# 在 Controller 中添加日志
import logging
logger = logging.getLogger(__name__)

@auth_bp.route("/profile")
@jwt_required()
def get_profile():
    try:
        user_id = int(get_jwt_identity())
        logger.info(f"User ID: {user_id}")
    except Exception as e:
        logger.error(f"Token error: {e}")
        raise
```

---

#### 问题 3: CORS 错误

**排查步骤**:
1. 检查后端 CORS 配置
2. 检查前端请求地址（端口是否正确）
3. 查看浏览器控制台 CORS 错误信息

**解决方案**:
```python
# mistskebook/app/__init__.py
from flask_cors import CORS

CORS(app, resources={
    r"/api/*": {
        "origins": ["http://localhost:5173"],
        "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization"]
    }
})
```

---

#### 问题 4: 前端路由 404

**排查步骤**:
1. 检查路由配置（`router/index.js`）
2. 检查组件路径是否正确
3. 检查是否配置 history 模式

**解决方案**:
```javascript
// frontend/src/router/index.js
const router = createRouter({
  history: createWebHistory(),  // 使用 History 模式
  routes
})
```

---

## 总结

这个项目是一个**功能完整、架构清晰**的智能错题本系统，主要特点：

✅ **前后端分离**: Vue 3 + Flask，职责清晰  
✅ **SCM 分层**: Controller-Service-Model，易于维护  
✅ **多 OCR 引擎**: 支持 Paddle/百度/阿里云，可切换  
✅ **AI 集成**: 豆包大模型题目分析  
✅ **知识图谱**: 标签关系可视化  
✅ **个性化推荐**: 多维度加权算法  
✅ **完整测试**: 10 个测试文件覆盖核心服务  
✅ **管理后台**: 独立的用户管理系统  

### 建议学习顺序

1. **第 1 步**: 从**错题管理模块**入手（最基础的 CRUD）
2. **第 2 步**: 理解**标签系统**（树形结构设计）
3. **第 3 步**: 掌握**认证系统**（JWT 流程）
4. **第 4 步**: 深入**OCR 与 AI**（第三方 API 集成）
5. **第 5 步**: 研究**知识图谱**和**推荐算法**（高级功能）

### 关键代码位置速查

| 功能 | 后端文件 | 前端文件 |
|------|---------|---------|
| 用户登录 | `auth_controller.py`, `auth_service.py` | `Login.vue`, `auth.js` |
| 错题列表 | `mistake_controller.py`, `mistake_service.py` | `Mistakes.vue`, `mistake.js` |
| 标签管理 | `tag_controller.py`, `tag_service.py` | `Tags.vue`, `tag.js` |
| OCR 识别 | `ocr_controller.py`, `ocr_service.py` | `OcrUpload.vue`, `ocr.js` |
| 知识图谱 | `knowledge_graph_service.py` | `KnowledgeGraph.vue` |
| 个性化推荐 | `recommendation_service.py` | `Practice.vue`, `recommendation.js` |
| 管理后台 | `admin_controller.py` | `AdminUsers.vue`, `admin.js` |

---

## 附录：文档资源

| 文档 | 路径 | 说明 |
|------|------|------|
| 项目总览 | `README.md` | 项目介绍、快速启动 |
| 架构详解 | `docs/ARCHITECTURE.md` | 后端分层架构详解 |
| API 文档 | `docs/API.md` | 全部 API 接口文档 |
| 测试文档 | `docs/TESTING.md` | 测试策略、用例清单 |
| 豆包指南 | `docs/DOUBAO_GUIDE.md` | 豆包 AI 配置指南 |
| API 状态 | `docs/API_STATUS_REPORT.md` | API 服务可用性报告 |
| 前端样式 | `docs/FRONTEND_STYLES.md` | 前端样式分布说明 |

---

**祝你学习顺利！** 🎓

如有问题，建议优先查阅上述文档或运行测试用例加深理解。
