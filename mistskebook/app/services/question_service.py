import base64
from typing import Any, Dict

from app.clients.doubao_client import DoubaoClient
from app.config.settings import AppSettings


class ImageQuestionRecognizer:
    def __init__(self, settings: AppSettings) -> None:
        self._client = DoubaoClient(settings)

    @staticmethod
    def _ensure_bytes(image_input: Any) -> bytes:
        if isinstance(image_input, bytes):
            return image_input
        if isinstance(image_input, str):
            return base64.b64decode(image_input)
        raise ValueError("图片数据类型不支持")

    def _parse_structured_result(self, text: str) -> Dict[str, str]:
        result: Dict[str, str] = {}
        try:
            q_start = text.find("【题目内容】：")
            q_end = text.find("【答案内容】：")
            if q_start >= 0 and q_end > q_start:
                result["question_text"] = text[q_start + len("【题目内容】："):q_end].strip()

            a_start = text.find("【答案内容】：")
            a_end = text.find("【修改/批注】：")
            if a_start >= 0:
                if a_end > a_start:
                    result["answer_text"] = text[a_start + len("【答案内容】："):a_end].strip()
                else:
                    ta_end = text.find("【总体分析】：")
                    if ta_end > a_start:
                        result["answer_text"] = text[a_start + len("【答案内容】："):ta_end].strip()
                    else:
                        result["answer_text"] = text[a_start + len("【答案内容】："):].strip()

            m_start = text.find("【修改/批注】：")
            m_end = text.find("【总体分析】：")
            if m_start >= 0:
                if m_end > m_start:
                    result["modifications"] = text[m_start + len("【修改/批注】："):m_end].strip()
                else:
                    result["modifications"] = text[m_start + len("【修改/批注】："):].strip()

            ta_start = text.find("【总体分析】：")
            if ta_start >= 0:
                result["overall_analysis"] = text[ta_start + len("【总体分析】："):].strip()
        except Exception:
            pass
        return result

    def _postprocess_math_symbols(self, text: str) -> str:
        symbol_mapping = {
            "\\times": "×",
            "\\div": "÷",
            "\\frac": "",
            "\\frac{}": "",
            "\\frac{}{}": "",
            "\\frac{": "",
            "}\\frac{": "/",
            "\\^2": "²",
            "\\^3": "³",
            "\\sqrt": "√",
            "\\sqrt{}": "√",
            "\\sqrt{": "√(",
            "}\\sqrt{": ")√(",
            "\\pi": "π",
            "\\cdot": "·",
            "\\ast": "×",
            "\\pm": "±",
            "\\mp": "∓",
            "\\leq": "≤",
            "\\geq": "≥",
            "\\neq": "≠",
            "\\approx": "≈",
            "\\cong": "≅",
            "\\equiv": "≡",
            "\\sum": "∑",
            "\\prod": "∏",
            "\\int": "∫",
            "\\partial": "∂",
            "\\infty": "∞",
            " times ": "×",
            " times": "×",
            "times ": "×",
            " divide ": "÷",
            " divide": "÷",
            "divide ": "÷",
            " over ": "/",
            " over": "/",
            "over ": "/",
            " squared": "²",
            "squared ": "²",
            " cube": "³",
            "cube ": "³",
            " sqrt": "√",
            "sqrt ": "√",
            "{}": "",
            "{": "",
            "}": "",
            "\\": "",
        }

        processed_text = text
        for old, new in symbol_mapping.items():
            processed_text = processed_text.replace(old, new)

        import re

        frac_pattern = r'\\frac\{([^\}]*)\}\{([^\}]*)\}'
        while re.search(frac_pattern, processed_text):
            processed_text = re.sub(frac_pattern, r"\1/\2", processed_text)

        processed_text = re.sub(r"\^2", "²", processed_text)
        processed_text = re.sub(r"\^3", "³", processed_text)
        processed_text = " ".join(processed_text.split())
        processed_text = processed_text.replace(" × ", "×").replace(" ×", "×").replace("× ", "×")
        return processed_text

    def recognize_question_from_image(self, image_bytes: Any, question_type_hint: str = "") -> Dict[str, Any]:
        if not image_bytes:
            return {"success": False, "error": "图片数据为空"}
        if not self._client.available():
            return {"success": False, "error": "SDK未安装或API未配置"}

        img_bytes = self._ensure_bytes(image_bytes)
        img_base64 = base64.b64encode(img_bytes).decode("utf-8")

        system_prompt = (
            "你是一个专业的内容识别助手，请精确提取图片中的所有内容，包括但不限于题目、答案、修改痕迹、笔记等。"
            "请对不同内容进行明确区分和说明，并在识别题目时同时给出答案。"
        )
        if question_type_hint:
            system_prompt += f"这是一道{question_type_hint}。"
        if "数学" in question_type_hint:
            system_prompt += (
                "请特别注意识别数学公式、符号和运算符，使用标准数学符号（如×、÷、²等）"
                "而不是LaTeX代码或英文单词，确保格式准确且与图片中的符号完全一致。"
            )

        messages = [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "请全面识别图片中的所有内容，不仅仅是题目！请注意以下要求：\n"
                            "1. 提取所有可见内容：题目、答案、批改标记、修改痕迹、笔记等\n"
                            "2. 如果图片里直接写了答案，请原样提取；如果没有直接写答案，请结合题目内容给出答案，并简要说明依据\n"
                            "3. 对不同类型的内容进行明确区分和说明\n"
                            "4. 不要使用LaTeX代码或英文单词\n"
                            "5. 请直接使用标准数学符号：乘号用×，除号用÷，平方用²等\n"
                            "6. 确保识别结果与图片中显示的符号完全一致\n\n"
                            "请按以下格式返回识别结果：\n"
                            "---\n"
                            "【题目内容】：题目原文\n"
                            "【答案内容】：答案部分（若未直接出现则给出推导后的答案）\n"
                            "【修改/批注】：修改痕迹、批注和其他标记\n"
                            "【总体分析】：对图片内容的整体描述和分析\n"
                            "---"
                        ),
                    },
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_base64}"}},
                ],
            },
        ]

        content = self._client.chat_completion(messages=messages, temperature=0.0, max_tokens=3072)
        if content is None:
            return {"success": False, "error": "返回格式异常或调用失败"}

        processed_content = self._postprocess_math_symbols(content.strip())
        result = self._parse_structured_result(processed_content)
        if result.get("overall_analysis") and not result.get("analysis_text"):
            result["analysis_text"] = result["overall_analysis"]
        result["question_content"] = processed_content
        return {"success": True, **result}

    def analyze_question(self, image_bytes: Any, question_type_hint: str = "数学题") -> Dict[str, Any]:
        recognition_result = self.recognize_question_from_image(image_bytes, question_type_hint)
        if not recognition_result.get("success", False):
            return recognition_result

        question_text = recognition_result.get("question_content", "")
        messages = [
            {"role": "system", "content": "你是一个题目分析助手，请提供详细解析。使用标准数学符号。"},
            {"role": "user", "content": f"请分析以下题目：\n{question_text}\n\n注意：回答中使用标准数学符号。"},
        ]
        analysis = self._client.chat_completion(messages=messages, temperature=0.0, max_tokens=2048)
        if analysis is None:
            return {"success": False, "error": "分析失败"}

        processed_analysis = self._postprocess_math_symbols(analysis.strip())
        return {
            "success": True,
            "question_content": question_text,
            "analysis": processed_analysis,
        }
