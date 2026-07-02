"""调试 PaddleOCR AI Studio 在线接口是否可用。

运行：
  python tools/debug_paddle_aistudio.py

说明：不会打印 access_token。
"""

import os
import sys

# 允许从项目根目录直接运行：
#   python mistskebook/tools/debug_paddle_aistudio.py
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.clients.paddle_ocr_client import PaddleOCRClient
from app.config.settings import AppSettings


def main() -> None:
    base_dir = os.path.dirname(os.path.dirname(__file__))
    img_path = os.path.join(base_dir, "samples", "images", "yingyu.jpg")
    with open(img_path, "rb") as f:
        img_bytes = f.read()

    settings = AppSettings.from_env()
    access_token = (getattr(settings, "aistudio_access_token", "") or "").strip()
    ocr_url = (getattr(settings, "aistudio_ocr_url", "") or "").strip()

    client = PaddleOCRClient(access_token=access_token)

    print("mode:", client.mode)
    print("url:", (ocr_url or "<default>"))

    res = client.recognize(img_bytes)
    print("success:", res.get("success"))
    print("provider:", res.get("provider"))
    if res.get("mode"):
        print("mode_used:", res.get("mode"))

    if not res.get("success"):
        err = (res.get("error") or "").strip()
        print("error:", err[:400])
        return

    text = res.get("full_text", "") or ""
    preview = text[:200] + ("..." if len(text) > 200 else "")
    print("text_preview:", preview)


if __name__ == "__main__":
    main()
