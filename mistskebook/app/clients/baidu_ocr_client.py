import base64
import json
from typing import Optional

import requests

from app.config.settings import AppSettings


class BaiduOCRClient:
    def __init__(self, settings: AppSettings) -> None:
        self._settings = settings
        self._token: Optional[str] = None

    def _get_token(self) -> str:
        if self._token:
            return self._token

        params = {
            "grant_type": "client_credentials",
            "client_id": self._settings.baidu_api_key,
            "client_secret": self._settings.baidu_secret_key,
        }
        resp = requests.post(self._settings.baidu_token_url, data=params, timeout=15)
        data = resp.json()
        if "access_token" not in data:
            raise RuntimeError(f"获取百度access_token失败: {data}")
        self._token = data["access_token"]
        return self._token

    def recognize(self, image_bytes: bytes) -> dict:
        try:
            token = self._get_token()
            img_base64 = base64.b64encode(image_bytes).decode("utf-8")
            url = f"{self._settings.baidu_ocr_url}?access_token={token}"
            headers = {"Content-Type": "application/x-www-form-urlencoded"}
            data = {
                "image": img_base64,
                "language_type": "CHN_ENG",
                "detect_direction": "true",
            }
            resp = requests.post(url, data=data, headers=headers, timeout=30)
            result = resp.json()
            if "words_result" not in result:
                return {
                    "success": False,
                    "error": f"百度OCR识别失败: {json.dumps(result, ensure_ascii=False)}",
                }

            lines = [item["words"] for item in result["words_result"]]
            return {
                "success": True,
                "provider": "baidu",
                "lines": lines,
                "full_text": "\n".join(lines),
                "line_count": len(lines),
            }
        except Exception as exc:
            return {"success": False, "error": f"百度OCR错误: {exc}"}
