from typing import Any, Optional

from app.config.settings import AppSettings

try:
    from alibabacloud_ocr20210707.client import Client as OcrClient
    from alibabacloud_ocr20210707 import models as ocr_models
    from alibabacloud_tea_openapi import models as open_api_models
    ALIYUN_OCR_AVAILABLE = True
except ImportError:
    ALIYUN_OCR_AVAILABLE = False
    OcrClient = Any
    ocr_models = None
    open_api_models = None


class AliyunOCRClient:
    def __init__(self, settings: AppSettings) -> None:
        self._settings = settings
        self._client: Optional[Any] = None

    def _get_client(self) -> Optional[Any]:
        if not ALIYUN_OCR_AVAILABLE or open_api_models is None:
            return None
        if self._client:
            return self._client
        try:
            config = open_api_models.Config(
                access_key_id=self._settings.aliyun_access_key_id,
                access_key_secret=self._settings.aliyun_access_key_secret,
            )
            config.endpoint = self._settings.aliyun_endpoint
            self._client = OcrClient(config)
            return self._client
        except Exception:
            return None

    def recognize(self, image_bytes: bytes) -> dict:
        if not ALIYUN_OCR_AVAILABLE or ocr_models is None:
            return {
                "success": False,
                "error": "阿里云OCR功能不可用：依赖包未安装。请执行: pip install alibabacloud-ocr20210707 alibabacloud-tea-openapi",
            }
        try:
            client = self._get_client()
            if client is None:
                return {"success": False, "error": "阿里云OCR客户端初始化失败"}

            import base64

            img_base64 = base64.b64encode(image_bytes).decode("utf-8")
            body = ocr_models.RecognizeAdvancedGeneralRequest(body=img_base64)
            resp = client.recognize_advanced_general(body)
            data = resp.body.data

            if not data or not data.lines:
                return {"success": False, "error": "阿里云OCR识别失败: 未返回结果"}

            lines = [line.text for line in data.lines]
            return {
                "success": True,
                "provider": "aliyun",
                "lines": lines,
                "full_text": "\n".join(lines),
                "line_count": len(lines),
            }
        except Exception as exc:
            return {"success": False, "error": f"阿里云OCR错误: {exc}"}
