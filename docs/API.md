# API 接口文档

## 概述

后端提供 RESTful API，基础路径统一为 `/api/`。全部接口（除注册/登录外）需要 JWT 认证。

### 通用响应格式

**成功响应**：
```json
{
  "success": true,
  "message": "success"
}
```

说明：成功时的业务数据会按接口不同出现在不同字段（例如 `user` / `mistakes` / `tags` / `statistics` / `graph` 等）。

**错误响应**：
```json
{
  "success": false,
  "error": "错误描述"
}
```
# API 接口文档

## 概述

后端提供 RESTful API，基础路径统一为 `/api/`。除注册、登录、密码重置申请、静态上传访问外，其余接口均需要 JWT 认证。

### 通用响应格式

**成功响应**：
```json
{
  "success": true,
  "message": "success"
}
```

说明：业务数据会根据接口出现在 `user`、`mistake`、`mistakes`、`tags`、`statistics`、`graph`、`session` 等字段中。

**错误响应**：
```json
{
  "success": false,
  "error": "错误描述"
}
```

### 认证方式

```http
Authorization: Bearer <token>
```

- 普通用户接口：`@jwt_required()`
- 管理员接口：`@admin_required`
- 用户端与管理端 token **完全隔离**

---

## 1. 认证接口

前缀：`/api/auth`

### POST /api/auth/register

注册新用户。**无需认证**。

### POST /api/auth/login

用户登录。**无需认证**。

说明：`username` 字段可传用户名或邮箱。

### POST /api/auth/admin/login

管理员登录。**无需认证**。

### GET /api/auth/profile

获取当前登录信息。

- 用户 token：返回用户资料
- 管理员 token：返回管理员资料

### PUT /api/auth/profile

更新当前用户资料。

### POST /api/auth/change-password

修改当前用户密码。

### POST /api/auth/logout

用户登出。

说明：JWT 无状态，客户端删除 token 即可。

### POST /api/auth/password-reset-request

提交密码重置申请。**无需认证**。

**请求体**：
```json
{
  "account": "test@example.com",
  "reason": "忘记密码"
}
```

说明：申请进入管理员审批流。存在待审批申请时，用户会被限制正常登录。

---

## 2. 错题接口

前缀：`/api/mistakes` | 权限：用户

### POST /api/mistakes

创建错题。

说明：兼容旧字段 `answer`，会映射到 `correct_answer`。

### GET /api/mistakes

获取错题列表。

| 参数 | 说明 |
|------|------|
| page | 页码，默认 1 |
| page_size | 每页数量，默认 20 |
| question_type | 按题型标签筛选 |
| error_reason | 按错因筛选 |
| difficulty | 按难度筛选 |
| start_date | 起始时间 |
| end_date | 结束时间 |
| keyword | 关键词 |
| tag_name | 标签名 |
| is_archived | 是否仅看归档题 |

说明：`question_type` 参数匹配的是 `Tag.type = question_type` 的标签名，不再读取 `mistakes.question_type` 字段。

### GET /api/mistakes/:id

获取错题详情。

### PUT /api/mistakes/:id

更新错题。

### DELETE /api/mistakes/:id

删除错题。

说明：当前实现为**逻辑删除**，不会物理删除历史学习记录。

### POST /api/mistakes/:id/archive

归档错题。

### POST /api/mistakes/:id/unarchive

取消归档。

### GET /api/mistakes/search

搜索错题。

| 参数 | 说明 |
|------|------|
| keyword | 必填 |
| page | 页码 |
| page_size | 每页数量 |

### POST /api/mistakes/process-image

处理图片错题。

### GET /api/mistakes/export

导出错题。

| 参数 | 说明 |
|------|------|
| format | 默认 `json` |
| question_type | 按题型标签导出 |
| category | 兼容旧参数，等价于 `question_type` |

### POST /api/mistakes/import

导入错题。

**请求体**：
```json
{
  "items": [
    {
      "question": "示例题目",
      "correct_answer": "A",
      "question_type_tags": ["单项选择"],
      "difficulty": 2,
      "tags": ["时态"]
    }
  ]
}
```

说明：导入导出中的题型统一通过 `question_type_tags` 或 `typed_tags.question_type` 表达，不再使用错题表字段题型。

约束：
- `items` 必须为数组
- 单次最多 500 条
- 导入不会恢复已逻辑删除记录

### GET /api/mistakes/statistics

获取仪表盘统计。

### GET /api/mistakes/analysis

获取分析统计。

| 参数 | 说明 |
|------|------|
| start_date | ISO 时间 |
| end_date | ISO 时间 |
| question_type | 按题型标签筛选 |
| error_reason | 按错因筛选 |

---

## 3. 标签接口

前缀：`/api/tags` | 权限：用户

### POST /api/tags

创建标签。

### GET /api/tags

获取标签列表。

| 参数 | 说明 |
|------|------|
| type | 按类型筛选 |

说明：返回系统标签与当前用户标签的并集。

### GET /api/tags/tree

获取标签树。

| 参数 | 说明 |
|------|------|
| type | 按类型筛选 |

### GET /api/tags/parents

获取可选父标签。

| 参数 | 说明 |
|------|------|
| type | 按类型筛选 |

### GET /api/tags/:id

获取标签详情。

### PUT /api/tags/:id

更新标签。

说明：
- 系统标签不允许普通用户修改
- 不允许跨用户修改
- `parent_id` 未传与传 `null` 语义不同

### DELETE /api/tags/:id

删除标签。

### POST /api/tags/import

导入标签。

### GET /api/tags/export

导出标签。

### GET /api/tags/statistics

获取标签统计。

---

## 4. 知识图谱接口

前缀：`/api/knowledge-graph` | 权限：用户

### GET /api/knowledge-graph

获取知识图谱。

说明：图谱数据位于响应的 `graph` 字段内。

### GET /api/knowledge-graph/stats

获取知识图谱统计。

说明：统计数据位于 `statistics` 字段内。

---

## 5. 学习接口

前缀：`/api/learning` | 权限：用户

### POST /api/learning/record

记录学习活动。

**请求体关键字段**：
- `mistake_id`
- `is_correct`
- `answer`
- `time_spent`
- `session_id`

说明：当前控制器读取字段名为 `answer`，不是 `user_answer`。

### GET /api/learning/progress

获取学习进度。

| 参数 | 说明 |
|------|------|
| tag_id | 可选，查询单个知识点 |

### GET /api/learning/records

获取学习记录。

| 参数 | 说明 |
|------|------|
| mistake_id | 按错题筛选 |
| days | 最近多少天，默认 7 |
| page | 页码 |
| page_size | 每页数量 |

### GET /api/learning/statistics

获取学习统计。

| 参数 | 说明 |
|------|------|
| days | 最近多少天，默认 7 |

### GET /api/learning/schedule

获取复习计划。

| 参数 | 说明 |
|------|------|
| days_ahead | 向后查看多少天，默认 7 |

### GET /api/learning/activities

获取最近学习活动。

| 参数 | 说明 |
|------|------|
| limit | 默认 10 |

### POST /api/learning/sessions

创建练习场次。

`practice_type` 可选值：`daily`、`review`、`weakness`、`custom`

### GET /api/learning/sessions

获取练习场次列表。

| 参数 | 说明 |
|------|------|
| page | 页码 |
| page_size | 每页数量 |
| status | `completed` / `in_progress` / `abandoned` |

### GET /api/learning/sessions/:id

获取练习场次详情。

### POST /api/learning/sessions/:id/complete

完成练习场次。

### POST /api/learning/sessions/:id/abandon

放弃练习场次。

---

## 6. 推荐接口

前缀：`/api/recommendations` | 权限：用户

### GET /api/recommendations

获取推荐错题列表。

### GET /api/recommendations/daily

每日推荐。

### GET /api/recommendations/weakness

薄弱点推荐。

### GET /api/recommendations/smart

智能推荐。

### GET /api/recommendations/insights

学习洞察分析。

---

## 7. OCR / AI / 上传接口

前缀：`/api/ocr`、`/api/ai`、`/api/upload` | 权限：用户

### GET /api/ocr/check-providers

检查当前可用服务商。

### POST /api/upload

上传图片。

### GET /api/uploads/:filename

访问本地上传文件。**无需认证**。

### POST /api/ocr/full

全图 OCR。

### POST /api/ocr/crop

区域 OCR。

### POST /api/ai/optimize

AI 文本优化。

### POST /api/ocr/with-ai

OCR + AI 组合接口。

### POST /api/ai/vision

AI 图片理解。

---

## 8. 题目识别接口

前缀：`/api` | 权限：用户

### POST /api/recognize-question

上传图片识别题目。

### POST /api/analyze-question

上传图片分析题目。

---

## 9. 配置接口

前缀：`/api/configs` | 权限：混合

### 系统配置（管理员）

#### GET /api/configs

获取系统配置。

| 参数 | 说明 |
|------|------|
| key | 可选，传入后只查单项 |

#### POST /api/configs

设置系统配置。

#### DELETE /api/configs/:key

删除系统配置。

### 推荐权重

#### GET /api/configs/recommendation/weights

获取当前登录用户的推荐权重。

#### POST /api/configs/recommendation/weights

设置当前登录用户的推荐权重。

说明：当前实现不是管理员专属，而是用户级配置。

### 系统信息

#### GET /api/system/info

获取系统信息。

### 用户 API 配置

#### GET /api/configs/api

获取当前用户 API 配置列表。

响应包含：`configs`、`provider_fields`

#### POST /api/configs/api

创建 API 配置。

#### PUT /api/configs/api/:id

更新 API 配置。

#### DELETE /api/configs/api/:id

删除 API 配置。

#### POST /api/configs/api/:id/activate

激活配置。

#### POST /api/configs/api/:id/deactivate

停用配置。

#### POST /api/configs/api/toggle-service

按服务类型整体开关。

**请求体**：
```json
{
  "provider_type": "ocr",
  "enabled": true
}
```

说明：`provider_type` 当前仅支持 `ocr`、`ai`、`oss`。

---

## 10. 管理后台接口

前缀：`/api/admin` | 权限：管理员

### GET /api/admin/users

获取用户列表。

| 参数 | 说明 |
|------|------|
| page | 页码 |
| page_size | 每页数量 |
| keyword | 搜索关键词 |

### POST /api/admin/users

管理员创建用户。

### PUT /api/admin/users/:id

管理员更新用户。

### DELETE /api/admin/users/:id

管理员删除用户。

### PATCH /api/admin/users/:id/role

修改用户角色。

### PATCH /api/admin/users/:id/status

启用或禁用用户。

### GET /api/admin/system-stats

获取系统统计。

### GET /api/admin/users/:id/details

获取用户详情与汇总统计。

### GET /api/admin/users/:id/mistakes

获取指定用户错题。

### GET /api/admin/users/:id/api-configs

获取指定用户 API 配置。

说明：密钥会做脱敏处理。

### GET /api/admin/users/:id/learning

获取指定用户学习记录。

### GET /api/admin/password-reset-requests

获取密码重置申请列表。

| 参数 | 说明 |
|------|------|
| page | 页码 |
| page_size | 每页数量 |
| status | 按状态筛选 |
| keyword | 按账号/用户名/邮箱筛选 |

### POST /api/admin/password-reset-requests/:id/review

审批密码重置申请。

**请求体**：
```json
{
  "action": "approve",
  "review_note": "已核实身份"
}
```

说明：审批通过时，响应中可能返回 `temp_password`。

---

## 11. 文档使用提醒

- 本文已按当前 controller 实现修正。
- 若后续接口继续演进，应优先以 `mistskebook/app/controllers/` 为准。
- 删除、导入、导出语义还需结合 `question.md` 一起看。
  "question_content": "题目文本",
