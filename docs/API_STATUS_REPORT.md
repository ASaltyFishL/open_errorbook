# API 服务配置报告

## 服务可用性总结

| 服务 | 状态 | 说明 |
|------|------|------|
| **阿里云 OCR** | ✅ 已启用 | 通用文字识别，支持中英文混合与数学符号 |
| **阿里云 OSS** | ✅ 已启用 | 图片对象存储，支持长期存储和 CDN 加速 |
| **豆包 AI** | ✅ 已启用 | 视觉理解 + 结构化识别，题目/答案/解析自动拆分 |
| **PaddleOCR** | ⚠️ 备选 | 基于 AI Studio API 调用，需要网络连接 |
| **百度 OCR** | ⚠️ 备选 | 已集成，需要配置 API 密钥 |

---

## 详细配置

### 1. 阿里云 OCR

**用途:** 通用文字识别（数学题、中英文混合）

**配置项:**

```env
ALIYUN_ACCESS_KEY_ID=<your_access_key_id>
ALIYUN_ACCESS_KEY_SECRET=<your_access_key_secret>
ALIYUN_ENDPOINT=ocr-api.cn-hangzhou.aliyuncs.com
```

**使用方式:**
- 前端选择"阿里云 OCR"
- API 调用: `provider=aliyun`

---

### 2. 阿里云 OSS

**用途:** 图片存储、CDN 加速

**配置项:**

```env
ALIYUN_OSS_ACCESS_KEY_ID=<your_oss_access_key_id>
ALIYUN_OSS_ACCESS_KEY_SECRET=<your_oss_access_key_secret>
ALIYUN_OSS_BUCKET=<your_bucket_name>
ALIYUN_OSS_ENDPOINT=oss-cn-shenzhen.aliyuncs.com
```

**功能:**
- 自动上传裁剪后的图片到 OSS
- 返回可公开访问的 URL
- 与识别流程无缝集成

---

### 3. 豆包 AI

**用途:** 图片视觉理解 → 结构化识别（题目、答案、解析）

**配置项:**

```env
DOUBAO_API_KEY=<your_doubao_api_key>
DOUBAO_MODEL=doubao-seed-1-6-lite-251015
```

**工作模式:**
1. **仅 AI 模式**: 图片 → 豆包视觉识别 → 结构化 JSON
2. **OCR + AI 模式**: OCR 文字 → 豆包结构化拆分 → JSON

> 详细使用指南见 [DOUBAO_GUIDE.md](DOUBAO_GUIDE.md)

---

### 4. PaddleOCR (AI Studio)

**用途:** 在线 OCR 识别

**配置项:**

```env
AISTUDIO_ACCESS_TOKEN=<your_aistudio_token>
```

---

### 5. 百度 OCR

**用途:** 通用文字识别（备选方案）

**配置项:**

```env
BAIDU_API_KEY=<your_baidu_api_key>
BAIDU_SECRET_KEY=<your_baidu_secret_key>
```

---

## 前端识别流程

```
用户上传图片
    ↓
vue-advanced-cropper 裁剪
    ↓
选择识别模式 + OCR 服务商
    ├─ 模式: OCR+AI（推荐）/ 仅 AI / 仅 OCR
    └─ 服务商: 阿里云 / PaddleOCR / 百度
    ↓
后端处理
    └─ 返回: {question, answer, wrong_answer, analysis}
    ↓
前端自动填充表单
    ↓
用户修改 + 保存
```

---

## 后端数据流

```
ocr_controller.py（HTTP 入口）
  ↓
ocr_service.py（OCR 编排）
  ├─ paddle_ocr_client.py → PaddleOCR
  ├─ aliyun_ocr_client.py → 阿里云 OCR
  └─ baidu_ocr_client.py  → 百度 OCR
      ↓
ai_optimizer.py（AI 结构化）
  └─ doubao_client.py → 豆包 AI

aliyun_oss_client.py（图片存储）
  └─ 阿里云 OSS
```

---

## 用户级 API 密钥管理

用户可在「设置 → API 密钥管理」页面自行配置各服务商密钥。用户配置优先于 `.env` 中的默认配置。

- 每个用户独立管理自己的 API 密钥
- 支持百度 OCR、豆包 AI、阿里云 OSS 三个服务商
- 同类服务商可创建多个配置，但同时只有一个处于激活状态

---

## 安全提示

- API 密钥通过 `.env` 文件管理，**不要提交到公开仓库**
- `.gitignore` 中已排除 `.env` 和 `.env.local`
- 生产环境通过 CI/CD 或密钥管理服务注入敏感信息

---

**最后更新:** 2025-07
