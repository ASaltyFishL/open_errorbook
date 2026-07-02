"""
PaddleOCR 客户端  两种模式（按优先级自动选择）：

1. AI Studio VL 在线模式   通过 access_token 调用飞桨 AI Studio 的
   Vision-Language 多模态大模型（默认：ernie-4.5-turbo-vl）做 OCR。
   内容列表中提供图片（base64）和提取文字的 prompt，通过
   /llm/lmapi/v3/chat/completions 接口发送。
2. 本地模式             直接调用本机 paddleocr 库（离线可用）

配置优先级：AISTUDIO_ACCESS_TOKEN  本地 paddleocr
"""
import base64
import logging
import time
from typing import Optional

import requests as http_requests

logger = logging.getLogger(__name__)

try:
    from paddleocr import PaddleOCR
    PADDLE_OCR_AVAILABLE = True
except ImportError:
    PADDLE_OCR_AVAILABLE = False
    PaddleOCR = None

# AI Studio chat completions 接口（VL 模型）
_AISTUDIO_CHAT_URL = "https://aistudio.baidu.com/llm/lmapi/v3/chat/completions"
# 默认使用的 Vision-Language 模型
_DEFAULT_VL_MODEL = "ernie-4.5-turbo-vl"


class PaddleOCRClient:
    """PaddleOCR 客户端  AI Studio VL 在线 / 本地 双模式"""

    def __init__(
        self,
        access_token: str = "",
        vl_model: str = "",
    ) -> None:
        """
        Args:
            access_token: AI Studio 访问令牌（填写后优先使用在线 VL 模式）
            vl_model:     要使用的 Vision-Language 模型（留空用默认 ernie-4.5-turbo-vl）
        """
        self._access_token = (access_token or "").strip()
        self._vl_model = (vl_model or "").strip() or _DEFAULT_VL_MODEL
        self._ocr: Optional[PaddleOCR] = None
        self._initialized = False
        # 可用性探测缓存（避免每次 check-providers 都发实际请求）
        self._availability: Optional[bool] = None
        self._availability_checked_at: float = 0.0

    #  当前模式 
    @property
    def mode(self) -> str:
        if self._access_token:
            return "aistudio"
        return "local"

    #  统一入口 
    def recognize(self, image_bytes: bytes) -> dict:
        """识别图片文字，按优先级自动选择模式"""
        if self._access_token:
            return self._recognize_via_aistudio(image_bytes)
        return self._recognize_local(image_bytes)

    # ==================================================================
    #  模式一：AI Studio VL 多模态大模型 OCR
    # ==================================================================
    def _recognize_via_aistudio(self, image_bytes: bytes) -> dict:
        """
        通过 AI Studio chat completions 接口，使用 Vision-Language 模型识别图片文字。
        鉴权：Authorization: token <AISTUDIO_ACCESS_TOKEN>
        """
        try:
            # 自动推断图片格式
            mime = "image/jpeg"
            if image_bytes[:4] == b'\x89PNG':
                mime = "image/png"

            img_b64 = base64.b64encode(image_bytes).decode("utf-8")
            headers = {
                "Authorization": f"token {self._access_token}",
                "Content-Type": "application/json",
            }
            payload = {
                "model": self._vl_model,
                "messages": [{
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:{mime};base64,{img_b64}"}
                        },
                        {
                            "type": "text",
                            "text": (
                                "请提取图片中的所有文字，严格按原文行序输出，每行一条内容，"
                                "不要加不存在的标题或分割线，不要解释，只输出原文内容。"
                            )
                        }
                    ]
                }],
                "stream": False,
            }
            resp = http_requests.post(
                _AISTUDIO_CHAT_URL,
                json=payload,
                headers=headers,
                timeout=30,
            )

            content_type = (resp.headers.get("content-type") or "").lower()

            if resp.status_code == 401:
                return {
                    "success": False,
                    "provider": "paddle",
                    "error": "AI Studio 访问令牌无效或已过期，请到个人中心重新获取",
                }

            if "text/html" in content_type:
                return {
                    "success": False,
                    "provider": "paddle",
                    "error": "AI Studio 接口返回 HTML，请检查网络连接",
                }

            if resp.status_code != 200:
                err_body = ""
                try:
                    err_body = resp.json().get("errorMsg", resp.text[:200])
                except Exception:
                    err_body = resp.text[:200]
                return {
                    "success": False,
                    "provider": "paddle",
                    "error": f"AI Studio 返回 {resp.status_code}: {err_body}",
                }

            data = resp.json()
            content = (
                data.get("choices", [{}])[0]
                .get("message", {})
                .get("content", "")
            )
            lines = [ln.strip() for ln in content.split("\n") if ln.strip()]
            full_text = "\n".join(lines)
            return {
                "success": True,
                "provider": "paddle",
                "lines": lines,
                "full_text": full_text,
                "line_count": len(lines),
                "text": full_text,
                "mode": f"aistudio-vl ({self._vl_model})",
            }

        except http_requests.ConnectionError:
            return {
                "success": False,
                "provider": "paddle",
                "error": "无法连接 AI Studio，请检查网络",
            }
        except Exception as exc:
            logger.exception("AI Studio VL OCR 请求异常")
            return {
                "success": False,
                "provider": "paddle",
                "error": f"AI Studio OCR 请求失败: {exc}",
            }

    # ==================================================================
    #  模式二：本地 paddleocr 库
    # ==================================================================
    def _recognize_local(self, image_bytes: bytes) -> dict:
        """本地调用 PaddleOCR 库"""
        if not PADDLE_OCR_AVAILABLE:
            return {
                "success": False,
                "provider": "paddle",
                "error": (
                    "PaddleOCR 未配置任何可用模式:\n"
                    "方式一: 在 .env 设置 AISTUDIO_ACCESS_TOKEN（AI Studio 在线）\n"
                    "方式二: pip install paddleocr（本地模式）"
                ),
            }

        try:
            if not self._initialized:
                self._ocr = PaddleOCR(
                    use_angle_cls=True,
                    lang="ch",
                    show_log=False,
                    use_gpu=False,
                )
                self._initialized = True

            if self._ocr is None:
                return {"success": False, "provider": "paddle", "error": "PaddleOCR 初始化失败"}

            from PIL import Image
            import io

            img = Image.open(io.BytesIO(image_bytes))
            result = self._ocr.ocr(img, cls=True)

            if not result or not result[0]:
                return {
                    "success": True,
                    "provider": "paddle",
                    "lines": [],
                    "full_text": "",
                    "line_count": 0,
                    "mode": "local",
                }

            lines = []
            for line in result[0]:
                if line and len(line) >= 2:
                    text = line[1]
                    if isinstance(text, tuple):
                        text = text[0]
                    if text and str(text).strip():
                        lines.append(str(text).strip())

            return {
                "success": True,
                "provider": "paddle",
                "lines": lines,
                "full_text": "\n".join(lines),
                "line_count": len(lines),
                "text": "\n".join(lines),
                "mode": "local",
            }
        except Exception as e:
            return {
                "success": False,
                "provider": "paddle",
                "error": f"PaddleOCR 识别失败: {str(e)}",
            }

    #  可用性检测 
    def available(self) -> bool:
        """检查 PaddleOCR 是否可用。
        在线模式：对 AI Studio models 列表接口发探测，结果缓存 60s。
        本地模式：检查 paddleocr 包是否已安装。
        """
        if not self._access_token:
            return PADDLE_OCR_AVAILABLE

        # 利用缓存，60 秒内不重复探测
        now = time.monotonic()
        if self._availability is not None and (now - self._availability_checked_at) < 60:
            return self._availability

        try:
            probe_headers = {
                "Authorization": f"token {self._access_token}",
            }
            # 探测模型列表接口（已确认可用）
            resp = http_requests.get(
                "https://aistudio.baidu.com/llm/lmapi/v3/models",
                headers=probe_headers,
                timeout=8,
            )
            ct = (resp.headers.get("content-type") or "").lower()
            self._availability = resp.status_code == 200 and "application/json" in ct
        except Exception:
            self._availability = False

        self._availability_checked_at = now
        return self._availability