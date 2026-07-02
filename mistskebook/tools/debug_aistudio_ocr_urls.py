"""探测 AI Studio OCR 在线接口 URL 是否可用。

运行：
  python mistskebook/tools/debug_aistudio_ocr_urls.py

说明：不会打印 access_token。
"""

import base64
import os
import sys
from datetime import datetime, timezone

import requests

# 允许从项目根目录直接运行
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.config.settings import AppSettings


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main() -> None:
    settings = AppSettings.from_env()
    token = (getattr(settings, "aistudio_access_token", "") or "").strip()
    if not token:
        print("AISTUDIO_ACCESS_TOKEN 为空")
        return

    img_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "samples", "images", "yingyu.jpg")
    with open(img_path, "rb") as f:
        img_bytes = f.read()

    img_b64 = base64.b64encode(img_bytes).decode("utf-8")

    urls = [
        "https://aistudio.baidu.com/llm/lmapi/v3/ocr/general",
        "https://aistudio.baidu.com/serving/online/v1/ocr/general",
        "https://aistudio.baidu.com/api/v1/ocr/general",
        "https://aistudio.baidu.com/llm/lmapi/v1/ocr/general",
    ]

    auth_headers = [
        ("token", f"token {token}"),
        ("bearer", f"Bearer {token}"),
        ("query", "<query>"),
    ]

    payload = {"image": img_b64, "language_type": "CHN_ENG"}

    for url in urls:
        for label, auth_value in auth_headers:
            url_to_call = url
            headers = {
                "Content-Type": "application/json",
                "Accept": "application/json",
                "x-bce-date": _utc_now(),
            }
            if label == "query":
                joiner = "&" if "?" in url_to_call else "?"
                url_to_call = f"{url_to_call}{joiner}access_token={token}"
            else:
                headers["Authorization"] = auth_value
            try:
                r = requests.post(
                    url_to_call,
                    json=payload,
                    headers=headers,
                    timeout=15,
                    allow_redirects=False,
                )
                ct = (r.headers.get("content-type") or "").lower()
                loc = r.headers.get("location")
                prefix = (r.text or "").strip()[:120].replace("\n", " ")

                json_ok = False
                if "application/json" in ct:
                    try:
                        _ = r.json()
                        json_ok = True
                    except Exception:
                        json_ok = False

                print(f"{r.status_code} {label:6} json={str(json_ok):5} ct={ct.split(';')[0]:18} {url_to_call}")
                if loc:
                    print(f"  location: {loc}")
                print(f"  body: {prefix}")
            except Exception as exc:
                print(f"ERR {label:6} {url}: {exc}")


if __name__ == "__main__":
    main()
