"""
OCR 识别结果数据模型
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional


@dataclass
class OCRResult:
    """OCR 识别结果"""

    success: bool
    provider: str = ""  # "baidu" or "aliyun"
    lines: List[str] = field(default_factory=list)
    full_text: str = ""
    line_count: int = 0
    error: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    def to_dict(self) -> dict:
        """转换为字典格式"""
        result = {
            "success": self.success,
            "provider": self.provider,
            "lines": self.lines,
            "full_text": self.full_text,
            "line_count": self.line_count,
            "timestamp": self.timestamp,
        }
        if self.error:
            result["error"] = self.error
        return result

    @classmethod
    def from_dict(cls, data: dict) -> "OCRResult":
        """从字典创建实例"""
        return cls(
            success=data.get("success", False),
            provider=data.get("provider", ""),
            lines=data.get("lines", []),
            full_text=data.get("full_text", ""),
            line_count=data.get("line_count", 0),
            error=data.get("error"),
            timestamp=data.get("timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )

    @classmethod
    def error_result(cls, error_message: str, provider: str = "") -> "OCRResult":
        """创建错误结果"""
        return cls(success=False, error=error_message, provider=provider)
