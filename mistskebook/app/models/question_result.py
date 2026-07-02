"""
题目识别结果数据模型
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict, Any


@dataclass
class QuestionResult:
    """题目识别结果"""

    success: bool
    question_type: str = ""  # 题目类型：选择题、填空题、解答题等
    stem: str = ""  # 题干
    options: List[str] = field(default_factory=list)  # 选项（选择题）
    answer: str = ""  # 答案
    analysis: str = ""  # 解析
    difficulty: str = ""  # 难度
    subject: str = ""  # 学科
    raw_text: str = ""  # 原始文本
    error: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    metadata: Dict[str, Any] = field(default_factory=dict)  # 额外元数据

    def to_dict(self) -> dict:
        """转换为字典格式"""
        result = {
            "success": self.success,
            "question_type": self.question_type,
            "stem": self.stem,
            "options": self.options,
            "answer": self.answer,
            "analysis": self.analysis,
            "difficulty": self.difficulty,
            "subject": self.subject,
            "raw_text": self.raw_text,
            "timestamp": self.timestamp,
        }
        if self.error:
            result["error"] = self.error
        if self.metadata:
            result["metadata"] = self.metadata
        return result

    @classmethod
    def from_dict(cls, data: dict) -> "QuestionResult":
        """从字典创建实例"""
        return cls(
            success=data.get("success", False),
            question_type=data.get("question_type", ""),
            stem=data.get("stem", ""),
            options=data.get("options", []),
            answer=data.get("answer", ""),
            analysis=data.get("analysis", ""),
            difficulty=data.get("difficulty", ""),
            subject=data.get("subject", ""),
            raw_text=data.get("raw_text", ""),
            error=data.get("error"),
            timestamp=data.get("timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            metadata=data.get("metadata", {}),
        )

    @classmethod
    def error_result(cls, error_message: str) -> "QuestionResult":
        """创建错误结果"""
        return cls(success=False, error=error_message)
