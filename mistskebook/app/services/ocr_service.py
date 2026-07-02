from app.clients.aliyun_ocr_client import AliyunOCRClient, ALIYUN_OCR_AVAILABLE
from app.clients.baidu_ocr_client import BaiduOCRClient
from app.clients.paddle_ocr_client import PaddleOCRClient
from app.config.settings import AppSettings


class OCRService:
    def __init__(self, settings: AppSettings) -> None:
        self._baidu = BaiduOCRClient(settings)
        self._aliyun = AliyunOCRClient(settings)
        self._paddle = PaddleOCRClient(
            access_token=getattr(settings, "aistudio_access_token", ""),
        )
        self._settings = settings

    def recognize_image(self, image_bytes: bytes, provider: str = "baidu") -> dict:
        if provider == "baidu":
            return self._baidu.recognize(image_bytes)
        if provider == "aliyun":
            return self._aliyun.recognize(image_bytes)
        if provider == "paddle":
            return self._paddle.recognize(image_bytes)
        return {"success": False, "error": f"不支持的OCR提供商: {provider}"}

    def paddle_available(self) -> bool:
        """检查 PaddleOCR 是否可用（网络服务可达或本地库已安装）"""
        return self._paddle.available()

    def paddle_mode(self) -> str:
        """返回 PaddleOCR 当前模式: server / local"""
        return self._paddle.mode

    def baidu_available(self) -> bool:
        """百度在线 OCR 是否已配置（API Key/Secret Key 是否填写）"""
        api_key = (getattr(self._settings, "baidu_api_key", "") or "").strip()
        secret_key = (getattr(self._settings, "baidu_secret_key", "") or "").strip()
        if not api_key or not secret_key:
            return False
        if api_key == "YOUR_BAIDU_API_KEY" or secret_key == "YOUR_BAIDU_SECRET_KEY":
            return False
        return True

    @staticmethod
    def aliyun_available() -> bool:
        return ALIYUN_OCR_AVAILABLE
