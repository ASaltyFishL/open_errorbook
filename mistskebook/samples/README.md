# 示例文件

本目录包含项目的示例文件和测试数据。

## 📁 目录结构

```
samples/
├── images/          # 示例图片
│   ├── shuxue.jpg      # 数学题目示例
│   ├── yingyu.jpg      # 英语题目示例
│   ├── 数学.png        # 数学题目示例（PNG 格式）
│   └── 英语.png        # 英语题目示例（PNG 格式）
└── README.md        # 本文件
```

## 🖼️ 示例图片说明

### images/

包含各学科的题目图片示例，用于测试 OCR 识别和题目解析功能。

**使用方式**:

1. **Web 界面测试**: 直接在前端上传这些图片进行测试
2. **API 测试**: 使用这些图片测试各个 API 接口
3. **开发调试**: 作为开发时的测试数据

**注意**: 这些图片不会被 Git 跟踪（除了 samples 目录内的文件）。项目根目录的图片会被 .gitignore 忽略。

## 💡 使用示例

### Python 代码示例

```python
from pathlib import Path
from app import create_app
from app.config.settings import AppSettings
from app.services.ocr_service import OCRService

# 初始化
settings = AppSettings.from_env()
ocr_service = OCRService(settings)

# 读取示例图片
image_path = Path("samples/images/shuxue.jpg")
with open(image_path, "rb") as f:
    image_bytes = f.read()

# 执行 OCR 识别
result = ocr_service.recognize_image(image_bytes, provider="baidu")
print("识别结果:", result["full_text"])
```

### cURL 测试示例

```bash
# 使用示例图片测试 OCR 接口
curl -X POST http://localhost:5000/api/recognize-question \
  -F "image=@samples/images/shuxue.jpg" \
  -F "question_type=数学"
```

## 📝 添加自己的示例

如果需要添加更多示例图片：

1. 将图片文件放入 `samples/images/` 目录
2. 使用描述性的文件名（建议包含学科或题型信息）
3. 支持的格式：JPG、PNG、JPEG、GIF

**文件命名建议**:
- `数学_选择题.jpg`
- `英语_阅读理解.png`
- `物理_计算题.jpg`

这样可以方便地区分不同类型的测试数据。
