---
name: project-navigation
description: 智能错题本项目导航规范，用于快速定位前端、后端、API、数据库、测试与论文材料
tags: [project, navigation, docs, frontend, backend, database]
---

# 智能错题本项目导航 Skill

## 1. 目标
- 为后续编码提供统一导航。
- 先定位文档，再定位代码。
- 减少重复翻找成本。
- 回答时优先引用权威来源。

## 2. 适用范围
- 适用于当前仓库全部内容。
- 覆盖前端、后端、数据库、测试。
- 覆盖论文材料与历史记录。
- 适合作为后续开发的总目录。

## 3. 使用原则（严格执行）
- 先判断问题类型。
- 再跳转对应权威文档。
- 再进入具体目录和文件。
- 不把草稿类文件当唯一依据。
- 若文档与代码冲突，以代码实现为准。
- 当前部分专题文档存在滞后，查阅后必须回到源码复核。
- 涉及前端视觉时，必须同时参考 `AGENTS.md`。
- 涉及删除、导入、导出时，必须查看 `question.md`。
- 涉及接口时，先看 `docs/API.md`，再立即核对 `mistskebook/app/controllers/`。
- 涉及后端职责边界时，先看 `docs/ARCHITECTURE.md`，再核对 `mistskebook/app/`。
- 涉及页面样式时，先看 `docs/FRONTEND_STYLES.md`，再核对实际 `.vue` 与 `global.scss`。
- 涉及测试时，优先看 `mistskebook/tests/`，文档仅作辅助。

## 4. 项目概览
- 项目名称：智能错题本系统。
- 项目形态：前后端分离 Web 应用。
- 前端技术：`Vue 3`、`Vite`、`Vue Router`、`Pinia`、`Element Plus`、`ECharts`、`SCSS`。
- 后端技术：`Flask`、`SQLAlchemy 2.x`、`MySQL`、`JWT`、`pytest`。
- 核心能力：错题管理、标签树、OCR、AI 识题、推荐、学习追踪、知识图谱、管理后台。

### 主入口
- 前端入口：`frontend/src/main.js`
- 前端路由：`frontend/src/router/index.js`
- 后端启动：`mistskebook/run.py`
- 应用工厂：`mistskebook/app/__init__.py`

## 5. 关键目录导航

### 根目录
- `README.md`：项目总览与快速启动。
- `PROJECT_GUIDE.md`：完整项目解读。
- `AGENTS.md`：前端设计硬约束。
- `question.md`：已确认问题与风险。
- `任务书.md`：毕业设计目标与边界。
- `草稿.txt`：讲稿与阶段说明。
- `检测文本.txt`：论文检测稿。
- `docs/`：正式工程文档。
- `database/`：数据库说明与迁移文档。
- `frontend/`：前端源码。
- `mistskebook/`：后端源码。
- `skills/`：仓库技能目录。

### docs/
- `docs/API.md`：后端接口定义。
- `docs/ARCHITECTURE.md`：后端分层架构。
- `docs/TESTING.md`：测试结构与运行方式。
- `docs/FRONTEND_STYLES.md`：样式分布与入口。
- `docs/DOUBAO_GUIDE.md`：豆包识题说明。
- `docs/API_STATUS_REPORT.md`：接口配置状态。
- `docs/论文架构.md`：论文章节参考。

### database/
- `database/init.sql.md`：数据库初始化结构。
- `database/insert_test_data.sql.md`：测试数据说明。
- `database/migrate_tree_tags.sql.md`：标签树迁移说明。
- `database/测试数据说明.md`：测试账号与验证信息。
- `database/generate_password_hash.py`：密码哈希生成脚本。

### frontend/
- `frontend/src/api/`：前端接口封装。
- `frontend/src/views/`：页面视图。
- `frontend/src/components/`：可复用组件。
- `frontend/src/layouts/`：用户端与管理端布局。
- `frontend/src/router/`：路由与权限守卫。
- `frontend/src/store/`：状态管理。
- `frontend/src/styles/`：全局样式。

### mistskebook/
- `mistskebook/app/controllers/`：接口路由层。
- `mistskebook/app/services/`：业务服务层。
- `mistskebook/app/database.py`：ORM 模型与 DB 基础。
- `mistskebook/app/clients/`：第三方 API 客户端。
- `mistskebook/app/config/`：环境配置。
- `mistskebook/tests/`：pytest 测试。
- `mistskebook/tools/`：调试、迁移、辅助脚本。

## 6. 文档分类索引

### A. 项目总览
- `README.md`：适合快速了解项目。
- `PROJECT_GUIDE.md`：适合系统性阅读。

### B. 架构与实现
- `docs/ARCHITECTURE.md`：看后端分层。
- `PROJECT_GUIDE.md`：看整体模块拆分。

### C. 接口与服务配置
- `docs/API.md`：接口字段与路径。
- `docs/API_STATUS_REPORT.md`：OCR、OSS、豆包配置状态。
- `docs/DOUBAO_GUIDE.md`：图片识题与 AI 相关说明。

### D. 数据库与迁移
- `database/init.sql.md`：核心表结构。
- `database/insert_test_data.sql.md`：测试数据内容。
- `database/migrate_tree_tags.sql.md`：标签树迁移。
- `database/测试数据说明.md`：测试账号与数据说明。

### E. 测试与验证
- `docs/TESTING.md`：测试文档总入口。
- `mistskebook/tests/`：测试代码落点。

### F. 前端规范与设计约束
- `docs/FRONTEND_STYLES.md`：样式分布。
- `AGENTS.md`：视觉、布局、文案硬限制。

### G. 论文与毕设材料
- `任务书.md`：任务来源。
- `docs/论文架构.md`：论文章节要求。
- `检测文本.txt`：论文正文材料。
- `论文/`、`定稿论文/`：论文过程稿与终稿材料。

### H. 风险与历史记录
- `question.md`：导入导出、逻辑删除风险。
- `草稿.txt`：演示讲稿与过程说明。
- `检测文本.txt`：内容参考，但不作为工程规范。

### I. 脚本与工具
- `dev-tools.py`：统一开发辅助。
- `init_db.py`：数据库初始化。
- `mistskebook/tools/`：迁移、调试、排查工具。

### J. 技能模板
- `skills/thesis-diagram/SKILL.md`：已有 skill 模板。
- `skills/project-navigation/SKILL.md`：本导航 skill。

## 7. 按问题类型查询

### 想看接口
1. 先看 `docs/API.md`
2. 再看 `mistskebook/app/controllers/`
3. 再看 `frontend/src/api/`
4. 认证扩展与密码重置优先看 `mistskebook/app/controllers/auth_controller.py`
5. 管理员明细接口优先看 `mistskebook/app/controllers/admin_controller.py`

### 想看后端架构
1. 先看 `docs/ARCHITECTURE.md`
2. 再看 `PROJECT_GUIDE.md`
3. 再看 `mistskebook/app/services/`

### 想看数据库设计
1. 先看 `mistskebook/app/database.py`
2. 再看 `database/init.sql.md`
3. 涉及迁移时看 `database/migrate_tree_tags.sql.md`

### 想改前端页面
1. 先看 `docs/FRONTEND_STYLES.md`
2. 再看 `AGENTS.md`
3. 再看对应 `frontend/src/views/` 或 `components/`
4. 若样式文档与源码不一致，以源码为准

### 想看路由与权限
1. 先看 `frontend/src/router/index.js`
2. 再看 `frontend/src/layouts/`
3. 后端权限配合看 `docs/API.md`

### 想看测试
1. 先看 `mistskebook/tests/`
2. 再看 `mistskebook/tests/conftest.py`
3. 再看具体 `test_*.py`
4. 最后参考 `docs/TESTING.md`

### 想看 OCR 或 AI 识题
1. 先看 `docs/DOUBAO_GUIDE.md`
2. 再看 `docs/API_STATUS_REPORT.md`
3. 再看 `mistskebook/app/services/ocr_service.py`
4. 再看 `mistskebook/app/services/question_service.py`
5. 再看 `mistskebook/app/clients/`

### 想看推荐与知识图谱
1. 先看 `PROJECT_GUIDE.md`
2. 再看 `mistskebook/app/services/recommendation_service.py`
3. 再看 `mistskebook/app/services/knowledge_graph_service.py`
4. 前端展示看 `frontend/src/views/Dashboard.vue`、`frontend/src/views/KnowledgeGraph.vue`

### 想查导入导出或删除逻辑
1. 必看 `question.md`
2. 再看 `docs/API.md`
3. 再看 `mistskebook/app/services/mistake_service.py`
4. 再看 `mistskebook/app/services/tag_service.py`

## 8. 前端导航规则
- 应用启动看 `frontend/src/main.js`。
- 页面映射看 `frontend/src/router/index.js`。
- 页面逻辑看 `frontend/src/views/`。
- 复用表单看 `frontend/src/components/`。
- 全局样式看 `frontend/src/styles/global.scss`。
- 用户端布局看 `frontend/src/layouts/MainLayout.vue`。
- 管理端布局看 `frontend/src/layouts/AdminLayout.vue`。

## 9. 后端导航规则
- 启动入口看 `mistskebook/run.py`。
- 应用注册看 `mistskebook/app/__init__.py`。
- 接口入口看 `mistskebook/app/controllers/`。
- 业务核心看 `mistskebook/app/services/`。
- 数据模型看 `mistskebook/app/database.py`。
- 第三方接入看 `mistskebook/app/clients/`。
- 配置读取看 `mistskebook/app/config/settings.py`。

## 10. 数据库导航规则
- ORM 定义先看 `mistskebook/app/database.py`。
- 初始化结构再看 `database/init.sql.md`。
- 树结构迁移看 `database/migrate_tree_tags.sql.md`。
- 测试数据看 `database/insert_test_data.sql.md`。
- 测试账号说明看 `database/测试数据说明.md`。

## 11. 测试导航规则
- 测试总览先看 `mistskebook/tests/`。
- 基础 fixture 看 `mistskebook/tests/conftest.py`。
- 认证测试看 `mistskebook/tests/test_auth_service.py`。
- 错题测试看 `mistskebook/tests/test_mistake_service.py`。
- 标签测试看 `mistskebook/tests/test_tag_service.py`。
- 学习测试看 `mistskebook/tests/test_learning_service.py`。
- 推荐测试看 `mistskebook/tests/test_recommendation_service.py`。
- 配置测试看 `mistskebook/tests/test_config_service.py`。
- 知识图谱测试看 `mistskebook/tests/test_knowledge_graph_service.py`。
- `docs/TESTING.md` 仅作辅助总览。

## 12. 风险与约束

### 前端设计硬约束
- 禁用紫色、靛蓝、蓝紫渐变。
- 禁用纯平背景。
- 禁用 Tailwind 默认色板。
- 禁用模板化 SaaS 布局。
- 文案必须短、具体。
- 图片与图标资源需遵循 `AGENTS.md` 规则。

### 数据风险
- 错题删除是逻辑删除。
- 导入不会恢复旧记录。
- 导出不等于完整备份。
- 标签导入导出无法可靠恢复树结构。
- 涉及恢复语义时必须先提醒风险。

### 权限风险
- 用户端与管理端 token 完全隔离。
- 管理员问题与普通用户问题要分开排查。

### 文档使用风险
- `README.md` 和 `PROJECT_GUIDE.md` 适合总览。
- 具体实现必须回到专题文档。
- 专题文档若有旧数字、旧接口、旧统计，以代码为准。
- 草稿与论文材料不能替代工程规范。

## 13. 推荐回答模板
当后续需要为本项目定位信息时，优先按以下格式组织：

1. 问题类型
2. 建议先读文件
3. 对应代码目录
4. 需要注意的约束
5. 若有风险，先提醒风险

示例：
- 问题类型：接口排查
- 先读：`docs/API.md`
- 再看：`frontend/src/api/`、`mistskebook/app/controllers/`
- 注意：区分用户端 token 和管理端 token

## 14. 输出检查清单
- [ ] 已判断问题属于哪一类。
- [ ] 已优先指向权威文档。
- [ ] 已给出对应代码目录。
- [ ] 已区分正式文档与草稿材料。
- [ ] 涉及前端时已提醒 `AGENTS.md`。
- [ ] 涉及删除、导入、导出时已提醒 `question.md`。
- [ ] 涉及权限时已区分用户端与管理端。
