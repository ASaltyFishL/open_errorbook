# 测试文档

## 概述

本项目使用 **pytest** 作为测试框架，基于 **SQLite 内存数据库**运行，不依赖外部 MySQL 服务。当前测试覆盖认证、错题、标签、学习、推荐、配置、知识图谱、模型工具、图像识题与部分集成场景，共 **10 个测试文件**，用例数量以 `mistskebook/tests/` 当前代码为准。

### 测试架构

```
测试层                        被测层
─────────────────────────────────────────
test_auth_service.py      →   AuthService
test_mistake_service.py   →   MistakeService
test_tag_service.py       →   TagService
test_learning_service.py  →   LearningService
test_recommendation_service.py → RecommendationService
test_config_service.py    →   ConfigService
test_knowledge_graph_service.py → KnowledgeGraphService
test_models_utils.py      →   ORM 模型 DTO + 工具函数
test_core_services.py     →   多服务 Mock 集成验证
test_image_question_recognizer.py → ImageQuestionRecognizer
```

### 设计原则

1. **零外部依赖**：使用 SQLite 内存库代替 MySQL，测试可在任何机器上裸跑
2. **事务隔离**：每条用例在独立事务中运行，结束自动回滚，用例间互不影响
3. **真实 ORM**：直接操作 SQLAlchemy ORM 模型，不使用 Mock DB（`test_core_services.py` 除外）
4. **Fixture 组织**：通过 `conftest.py` 提供种子数据，按需组合

---

## 运行方式

### 前置条件

```bash
cd mistskebook
pip install -r requirements.txt   # 确保 pytest 已安装
```

### 运行全部测试

```bash
python -m pytest tests/ -v
```

### 运行单个测试文件

```bash
python -m pytest tests/test_auth_service.py -v
python -m pytest tests/test_mistake_service.py -v
python -m pytest tests/test_tag_service.py -v
```

### 运行单个测试类或方法

```bash
python -m pytest tests/test_auth_service.py::TestAuthServiceRegister -v
python -m pytest tests/test_auth_service.py::TestAuthServiceRegister::test_register_success -v
```

### 查看详细失败信息

```bash
python -m pytest tests/ -v --tb=long
```

### 查看测试覆盖率（需安装 pytest-cov）

```bash
pip install pytest-cov
python -m pytest tests/ --cov=app --cov-report=term-missing
```

---

## 测试 Fixtures（conftest.py）

所有 fixture 定义在 `mistskebook/tests/conftest.py`，使用 SQLite 内存引擎。

### 基础设施

| Fixture | 作用域 | 说明 |
|---------|--------|------|
| `_create_tables` | session | 测试开始时创建全部 ORM 表，结束后销毁 |
| `db` | function | 每条用例独立的数据库 Session，结束自动回滚事务 |

### 种子数据

| Fixture | 依赖 | 说明 |
|---------|------|------|
| `seed_user` | db | 创建普通用户 `testuser`（密码 `123456`，年级「高一」） |
| `seed_admin` | db | 创建管理员 `admin`（密码 `admin123456`） |
| `seed_tags` | db, seed_user | 创建 3 个标签：系统父标签「时态」→ 系统子标签「一般现在时」+ 用户标签「我的标签」 |
| `seed_mistake` | db, seed_user | 创建 1 道填空题 + 关联标签「从句」 |

### 使用方式

```python
class TestExample:
    def test_something(self, db, seed_user, seed_tags):
        """db 自动注入当前测试的 Session，seed_user/seed_tags 预填数据"""
        svc = TagService(db)
        tags = svc.get_tags(user_id=seed_user.id)
        assert len(tags) > 0
```

---

## 测试用例清单

### 1. test_auth_service.py — 认证服务

| 测试类 | 用例 | 验证内容 |
|--------|------|----------|
| **TestAuthServicePassword** | test_hash_and_verify | bcrypt 密码哈希与验证 |
| **TestAuthServiceRegister** | test_register_success | 正常注册用户 |
| | test_register_with_nickname | 注册时传入昵称 |
| | test_register_duplicate_username | 重复用户名抛出 ValueError |
| | test_register_duplicate_email | 重复邮箱抛出 ValueError |
| **TestAuthServiceAuthenticate** | test_authenticate_user_success | 用户名密码登录成功 |
| | test_authenticate_user_by_email | 邮箱登录成功 |
| | test_authenticate_user_wrong_password | 密码错误抛出异常 |
| | test_authenticate_user_not_found | 用户不存在抛出异常 |
| | test_authenticate_disabled_user | 已禁用账号抛出异常 |
| | test_authenticate_user_blocked_when_reset_pending | 待审批重置申请时禁止登录 |
| | test_authenticate_admin_success | 管理员登录成功 |
| | test_authenticate_admin_wrong_password | 管理员密码错误 |
| | test_create_admin | 创建管理员成功 |
| | test_create_admin_duplicate | 重复管理员用户名 |
| **TestAuthServiceProfile** | test_get_user_by_id | 按 ID 获取用户 |
| | test_get_user_not_found | 用户不存在返回 None |
| | test_update_profile | 更新昵称和年级 |
| | test_update_profile_not_found | 更新不存在的用户 |
| | test_change_password | 修改密码成功 |
| | test_change_password_wrong_current | 旧密码错误 |
| | test_change_password_too_short | 新密码过短 |
| **TestAuthServiceAdmin** | test_list_users | 管理员获取用户列表 |
| | test_list_users_keyword | 按关键词搜索用户 |
| | test_admin_create_user | 管理员创建用户 |
| | test_admin_create_user_short_password | 密码过短拒绝 |
| | test_admin_update_user | 管理员更新用户信息 |
| | test_set_user_role | 设置用户角色 |
| | test_set_user_role_invalid | 非法角色拒绝 |
| | test_set_user_active | 启用/禁用账号 |
| | test_admin_delete_user | 管理员删除用户 |
| **TestPasswordResetRequest** | test_create_password_reset_request | 创建密码重置申请 |
| | test_create_password_reset_request_duplicate_pending | 阻止重复待审批申请 |
| | test_review_password_reset_request_approve | 管理员批准并重置默认密码 |
| | test_review_password_reset_request_reject | 管理员驳回申请 |
| | test_list_password_reset_requests | 分页获取申请列表 |

### 2. test_mistake_service.py — 错题服务

| 测试类 | 用例 | 验证内容 |
|--------|------|----------|
| **TestMistakeCreate** | test_create_basic | 创建最简错题 |
| | test_create_with_tags | 创建错题并关联标签（验证 mistake_tags 行） |
| | test_create_full_fields | 全字段创建（选项、图片路径等） |
| **TestMistakeQuery** | test_get_by_id | 按 ID 获取错题 |
| | test_get_wrong_user | 错误用户 ID 返回 None |
| | test_get_by_user | 获取用户全部错题 |
| | test_pagination | 分页查询 |
| | test_search | 关键词搜索 |
| **TestMistakeUpdate** | test_update | 更新错题内容 |
| | test_update_not_found | 更新不存在的错题 |
| | test_update_tags | 更新错题标签 |
| **TestMistakeDelete** | test_delete | 删除错题 |
| | test_delete_not_found | 删除不存在的错题 |
| | test_delete_mistake_keeps_learning_history | 逻辑删除后保留学习历史 |
| **TestMistakeArchive** | test_archive_and_unarchive | 归档和取消归档 |
| | test_archive_not_found | 归档不存在的错题 |
| **TestMistakeAddTags** | test_creates_new_tag | 自动创建不存在的标签（验证 user_id） |
| | test_reuses_existing | 复用已有标签 |
| **TestMistakeExport** | test_export_json | 导出 JSON 格式 |
| **TestMistakeImport** | test_import_json | 导入 JSON 数据 |
| **TestMistakeDashboard** | test_dashboard_statistics | 仪表盘统计数据 |
| **TestMistakeAnalysis** | test_analysis_statistics | 数据分析统计（30 天趋势，支持错因筛选） |

### 3. test_tag_service.py — 标签服务

| 测试类 | 用例 | 验证内容 |
|--------|------|----------|
| **TestTagCreate** | test_create_tag | 创建用户标签 |
| | test_create_system_tag | 创建系统标签（user_id=None） |
| | test_create_tag_with_parent | 创建带父标签的标签 |
| | test_create_tag_duplicate_returns_existing | 同名标签返回已有 |
| | test_create_tag_invalid_parent | 无效父标签 ID 抛出 ValueError |
| **TestTagQuery** | test_get_tag_by_id | 按 ID 获取 |
| | test_get_tag_by_name | 按名称获取 |
| | test_get_tags_with_user_isolation | 用户只能看到系统标签 + 自己的标签 |
| | test_get_tags_by_type | 按类型筛选 |
| | test_get_tag_tree | 获取树形结构（父节点含 children） |
| | test_get_parent_tags | 获取所有顶级标签 |
| **TestTagUpdate** | test_update_tag_name | 修改标签名称 |
| | test_update_system_tag_rejected | 普通用户不能修改系统标签 |
| | test_update_other_user_tag_rejected | 不能修改其他用户的标签 |
| | test_update_tag_self_parent_rejected | 标签不能设为自身的子标签 |
| | test_update_tag_duplicate_name | 重名拒绝 |
| **TestTagDelete** | test_delete_tag | 删除标签 |
| | test_delete_system_tag_rejected | 不能删除系统标签 |
| | test_delete_tag_children_promoted | 删除父标签后子标签提升到顶级 |
| **TestTagImport** | test_import_tags | 批量导入标签 |
| **TestTagStatistics** | test_get_tag_statistics | 标签统计信息 |
| **TestTagToDict** | test_system_tag_is_system_true | 系统标签 is_system=True |
| | test_user_tag_is_system_false | 用户标签 is_system=False |

### 4. test_learning_service.py — 学习进度服务

| 测试类 | 用例 | 验证内容 |
|--------|------|----------|
| **TestLearningProgress** | test_create_on_first | 首次学习创建进度记录 |
| | test_increases_on_correct | 答对分数增加 |
| | test_decreases_on_wrong | 答错分数减少 |
| | test_mastery_level_transition | 分数变化触发等级变迁 |
| | test_fast_answer_bonus | 快速答题加分 |
| | test_score_clamped | 分数限制在 [0, 1] 范围 |
| **TestRecordLearningActivity** | test_record_activity | 记录学习活动 |
| | test_record_updates_tag_progress | 记录活动自动更新关联标签进度 |
| **TestLearningQuery** | test_get_progress | 获取学习进度 |
| | test_get_records | 获取学习记录 |
| | test_pagination | 分页查询 |
| **TestLearningStatistics** | test_statistics_basic | 学习统计基本数据 |
| **TestReviewSchedule** | test_never_reviewed_items_included | 从未复习的知识点以最高优先级加入 |
| | test_reviewed_items_scheduled | 已复习项按间隔排入计划 |
| **TestRecentActivities** | test_recent_activities | 获取最近学习活动 |
> **备注**：练习场次接口已完整实现，当前测试覆盖仍以学习记录、统计和进度为主，后续可继续补充场次专项测试。
### 5. test_recommendation_service.py — 推荐服务

| 测试类 | 用例 | 验证内容 |
|--------|------|----------|
| **TestPreloadScoringData** | test_returns_all_keys | 预加载数据包含所有必要键 |
| | test_tag_map_populated | 标签映射正确填充 |
| **TestCalculateMistakeScore** | test_score_positive | 评分结果为正数 |
| | test_higher_difficulty_higher_severity | 难度越高分数越高 |
| **TestGetRecommendedMistakes** | test_empty_when_no_mistakes | 无错题返回空列表 |
| | test_returns_sorted_list | 返回按分数排序的列表 |
| | test_result_has_required_fields | 返回结果包含必要字段 |
| **TestGetByQuestionType** | test_filter_by_type | 按题型筛选推荐 |
| **TestDailyAndWeakness** | test_daily_recommendation | 每日推荐 |
| | test_weakness_recommendation | 薄弱点推荐 |

### 6. test_config_service.py — 配置服务

| 测试类 | 用例 | 验证内容 |
|--------|------|----------|
| **TestSystemConfig** | test_set_and_get | 写入并读取配置 |
| | test_not_found | 不存在的键返回 None |
| | test_update_existing | 更新已有配置 |
| | test_get_all | 获取全部配置 |
| | test_delete | 删除配置 |
| | test_delete_nonexistent | 删除不存在的配置 |
| **TestRecommendationWeights** | test_default_weights | 默认权重之和 ≈ 1 |
| | test_default_weights_with_user | 新用户获取默认权重 |
| | test_set_and_get | 写入并读取用户级权重 |
| | test_different_users_isolated | 不同用户权重独立存储 |
| **TestSystemInfo** | test_get_system_info | 获取系统信息 |
| **TestProviderFields** | test_provider_fields | 各服务商字段定义（百度/豆包/阿里云OSS） |
| **TestUserApiConfig** | test_create | 创建 API 配置 |
| | test_second_inactive | 第二个配置默认不激活 |
| | test_missing_required | 缺少必填字段拒绝 |
| | test_invalid_provider | 非法服务商拒绝 |
| | test_get_list | 获取配置列表 |
| | test_update | 更新 API 配置 |
| | test_delete | 删除 API 配置 |
| | test_activate | 激活配置（自动停用同类其他） |
| | test_deactivate | 停用配置 |
| **TestBuildUserSettings** | test_no_active_returns_base | 无激活配置返回基础设置 |
| | test_overrides_baidu_keys | 用户配置覆盖 .env 默认值 |

### 7. test_knowledge_graph_service.py — 知识图谱服务（7 条）

| 测试类 | 用例 | 验证内容 |
|--------|------|----------|
| **TestPresetTree** | test_with_hint | 数据不足（< 3 题）降级为预置树 |
| | test_empty | 无系统标签时返回空 |
| **TestKnowledgeGraph** | test_structure | 图谱包含 nodes 和 links |
| | test_has_type_nodes | 存在分类节点 |
| | test_has_tag_nodes | 存在标签节点 |
| | test_has_links | 存在关联边 |
| | test_node_has_mastery | 节点包含掌握度信息 |
| **TestKnowledgeStats** | test_get_stats | 统计信息（total_tags, mastery_distribution, weak_tags） |

### 8. test_models_utils.py — 模型与工具（13 条）

| 测试类 | 用例 | 验证内容 |
|--------|------|----------|
| **TestOCRResult** | test_to_dict / test_to_dict_with_error / test_from_dict / test_error_result | OCR 结果序列化、反序列化、错误构造 |
| **TestQuestionResult** | test_to_dict / test_from_dict / test_error_result / test_metadata_included | 题目结果 DTO 完整性 |
| **TestAllowedFile** | test_allowed_extensions / test_disallowed | 文件扩展名白名单检查 |
| **TestDecodeBase64Image** | test_with_header / test_without_header | Base64 图片解码（带/不带 data URI 头） |
| **TestCropImageBytes** | test_crop_basic / test_crop_small_region | 图片裁剪功能 |

### 9. test_core_services.py — Mock 集成验证（6 条）

使用 `unittest.mock` 的 MagicMock 替代数据库，验证服务接口调用：

| 用例 | 验证内容 |
|------|----------|
| test_auth_service_register_user | 用户注册调用了 db.add + db.commit |
| test_mistake_service_create_mistake | 错题创建正确传参 |
| test_tag_service_create_tag | 标签创建正确传参 |
| test_learning_service_update_progress | 学习进度更新 |
| test_recommendation_service_calculate_score | 推荐分数计算（使用预加载数据） |
| test_config_service_get_recommendation_weights | 获取默认推荐权重 |

### 10. test_image_question_recognizer.py — AI 题目识别（4 条）

| 用例 | 验证内容 |
|------|----------|
| test_init | ImageQuestionRecognizer 初始化 |
| test_recognize_question_from_image | 图片题目识别（Mock DoubaoClient） |
| test_analyze_question | 题目分析（Mock DoubaoClient） |
| test_error_handling | 无效输入错误处理 |

---

## 测试配置

### pyproject.toml

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = "test_*.py"
python_classes = "Test*"
python_functions = "test_*"
addopts = "-v --tb=short -q"
```

### 数据库引擎

测试使用 SQLite 内存数据库，通过 `PRAGMA foreign_keys = ON` 启用外键约束，最大程度模拟 MySQL 行为。

```python
# conftest.py 核心逻辑
engine = create_engine("sqlite:///:memory:")
# 每条测试用例：
#   1. 开启事务
#   2. 执行测试
#   3. 回滚事务（不留痕迹）
```

### 已知限制

| 差异点 | 说明 |
|--------|------|
| JSON 列 | SQLite 不原生支持 JSON 类型，存为 TEXT |
| ENUM 列 | SQLite 不检查 ENUM 约束，MySQL 严格检查 |
| 自增 ID | SQLite 与 MySQL 的自增策略略有不同 |
| 日期函数 | 部分 MySQL 日期函数在 SQLite 中不可用 |

> 这些差异不影响业务逻辑正确性验证，仅需注意边界测试场景。

---

## 最近测试结果

```
========== 158 passed, 1 warning in 29.57s ==========
```

- **通过**：158 条
- **失败**：0 条
- **错误**：0 条
- **警告**：1 条（SQLAlchemy `Query.get()` 弃用提示，不影响功能）
