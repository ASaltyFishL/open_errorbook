"""Models (OCRResult / QuestionResult) & Utils (image_utils) 单元测试"""

import base64
import io
import pytest
from PIL import Image


# ═══════════════════════════════════════════════
# OCRResult
# ═══════════════════════════════════════════════

class TestOCRResult:
    def test_to_dict(self):
        from app.models.ocr_result import OCRResult
        r = OCRResult(
            success=True,
            provider="baidu",
            lines=["hello", "world"],
            full_text="hello\nworld",
            line_count=2,
        )
        d = r.to_dict()
        assert d["success"] is True
        assert d["provider"] == "baidu"
        assert d["line_count"] == 2
        assert "error" not in d  # 无错误时不包含 error 字段

    def test_to_dict_with_error(self):
        from app.models.ocr_result import OCRResult
        r = OCRResult(success=False, error="timeout")
        d = r.to_dict()
        assert d["success"] is False
        assert d["error"] == "timeout"

    def test_from_dict(self):
        from app.models.ocr_result import OCRResult
        d = {"success": True, "provider": "aliyun", "lines": ["a"], "full_text": "a", "line_count": 1}
        r = OCRResult.from_dict(d)
        assert r.provider == "aliyun"
        assert r.lines == ["a"]

    def test_error_result(self):
        from app.models.ocr_result import OCRResult
        r = OCRResult.error_result("连接失败", provider="baidu")
        assert r.success is False
        assert r.error == "连接失败"
        assert r.provider == "baidu"


# ═══════════════════════════════════════════════
# QuestionResult
# ═══════════════════════════════════════════════

class TestQuestionResult:
    def test_to_dict(self):
        from app.models.question_result import QuestionResult
        r = QuestionResult(
            success=True,
            question_type="选择题",
            stem="1+1=?",
            options=["A.1", "B.2"],
            answer="B",
        )
        d = r.to_dict()
        assert d["stem"] == "1+1=?"
        assert "error" not in d

    def test_from_dict(self):
        from app.models.question_result import QuestionResult
        d = {"success": True, "question_type": "填空题", "stem": "Fill in ____"}
        r = QuestionResult.from_dict(d)
        assert r.question_type == "填空题"

    def test_error_result(self):
        from app.models.question_result import QuestionResult
        r = QuestionResult.error_result("识别失败")
        assert r.success is False
        assert r.error == "识别失败"

    def test_metadata_included(self):
        from app.models.question_result import QuestionResult
        r = QuestionResult(success=True, metadata={"source": "doubao"})
        d = r.to_dict()
        assert d["metadata"]["source"] == "doubao"


# ═══════════════════════════════════════════════
# image_utils
# ═══════════════════════════════════════════════

class TestAllowedFile:
    def test_allowed_extensions(self):
        from app.utils.image_utils import allowed_file
        assert allowed_file("photo.jpg") is True
        assert allowed_file("photo.jpeg") is True
        assert allowed_file("photo.png") is True
        assert allowed_file("photo.gif") is True

    def test_disallowed_extensions(self):
        from app.utils.image_utils import allowed_file
        assert allowed_file("photo.bmp") is False
        assert allowed_file("photo.pdf") is False
        assert allowed_file("script.py") is False
        assert allowed_file("noext") is False


class TestDecodeBase64Image:
    def test_decode_with_header(self):
        from app.utils.image_utils import decode_base64_image
        raw = b"hello"
        encoded = "data:image/png;base64," + base64.b64encode(raw).decode()
        result = decode_base64_image(encoded)
        assert result == raw

    def test_decode_without_header(self):
        from app.utils.image_utils import decode_base64_image
        raw = b"world"
        encoded = base64.b64encode(raw).decode()
        result = decode_base64_image(encoded)
        assert result == raw


class TestCropImageBytes:
    def _make_image_bytes(self, width=100, height=100) -> bytes:
        """创建测试用 PNG 图片字节"""
        img = Image.new("RGB", (width, height), color="red")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()

    def test_crop_basic(self):
        from app.utils.image_utils import crop_image_bytes
        img_bytes = self._make_image_bytes(200, 200)
        crop = {"x": 10, "y": 10, "width": 50, "height": 50}
        result_bytes, fmt = crop_image_bytes(img_bytes, crop)
        assert fmt == "PNG"
        # 验证裁剪后的尺寸
        result_img = Image.open(io.BytesIO(result_bytes))
        assert result_img.size == (50, 50)

    def test_crop_small_region(self):
        from app.utils.image_utils import crop_image_bytes
        img_bytes = self._make_image_bytes(100, 100)
        crop = {"x": 0, "y": 0, "width": 1, "height": 1}
        result_bytes, fmt = crop_image_bytes(img_bytes, crop)
        result_img = Image.open(io.BytesIO(result_bytes))
        assert result_img.size == (1, 1)
