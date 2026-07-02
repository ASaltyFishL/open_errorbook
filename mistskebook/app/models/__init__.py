"""
Models 模块 - 数据模型定义

此模块定义应用中使用的数据模型（类似 SSM 中的 Entity/DTO 层）
"""

from app.models.ocr_result import OCRResult
from app.models.question_result import QuestionResult

__all__ = ["OCRResult", "QuestionResult"]
