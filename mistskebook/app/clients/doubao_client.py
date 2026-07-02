from typing import Any, Dict, List, Optional

from app.config.settings import AppSettings

Ark = None
VOLCENGINE_SDK_AVAILABLE = False

import_paths = [
    ("volcenginesdkarkruntime.resources.chat.chat", "volcenginesdkarkruntime.resources.chat.chat"),
    ("volcenginesdkarkruntime", "volcenginesdkarkruntime"),
    ("volcengine.ark", "volcengine.ark"),
]

for import_path, _ in import_paths:
    try:
        if import_path == "volcenginesdkarkruntime.resources.chat.chat":
            from volcenginesdkarkruntime.resources.chat.chat import Ark
        elif import_path == "volcenginesdkarkruntime":
            from volcenginesdkarkruntime import Ark
        elif import_path == "volcengine.ark":
            from volcengine.ark import Ark
        VOLCENGINE_SDK_AVAILABLE = True
        break
    except ImportError:
        continue
    except Exception:
        continue


class DoubaoClient:
    def __init__(self, settings: AppSettings) -> None:
        self._settings = settings
        self._client: Optional[Any] = None

    def available(self) -> bool:
        if not VOLCENGINE_SDK_AVAILABLE or Ark is None:
            return False
        if not self._settings.doubao_api_key or self._settings.doubao_api_key.startswith("YOUR_"):
            return False
        return True

    def _get_client(self) -> Optional[Any]:
        if not self.available():
            return None
        if self._client is None:
            try:
                self._client = Ark(
                    base_url=self._settings.doubao_base_url,
                    api_key=self._settings.doubao_api_key,
                )
            except Exception:
                return None
        return self._client

    def chat_completion(self, messages: List[Dict[str, Any]], *, temperature: float, max_tokens: int) -> Optional[str]:
        client = self._get_client()
        if client is None:
            return None
        completion = client.chat.completions.create(
            model=self._settings.doubao_model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        if completion.choices and len(completion.choices) > 0:
            content = completion.choices[0].message.content
            return content.strip() if content else ""
        return None
