from app.clients.doubao_client import DoubaoClient
from app.config.settings import AppSettings


class AIOptimizer:
    def __init__(self, settings: AppSettings) -> None:
        self._client = DoubaoClient(settings)

    def optimize_text(self, text: str, hint: str = "") -> str:
        if not text.strip():
            return text
        if not self._client.available():
            return text

        system_prompt = (
            "你是一个OCR纠错助手。"
            "现在给你一段从试题或演算步骤OCR得到的文本，可能包含字符错误、漏掉的符号、"
            "指数/分式被写成普通数字等问题。"
            "请在不改变题目原本含义的前提下，尽量修正这些问题，使公式和文字更符合正常书写习惯。"
            "保持合理的行结构，用换行分隔。不要添加解释，只输出修正后的内容。"
        )
        if hint:
            system_prompt += f" 场景提示：{hint}"

        content = self._client.chat_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": text},
            ],
            temperature=0.2,
            max_tokens=2048,
        )
        return content if content is not None else text
