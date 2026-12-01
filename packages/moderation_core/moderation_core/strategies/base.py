from abc import ABC, abstractmethod
from typing import List, Dict, Any
from moderation_core.schemas import ContentPayload


class BasePromptStrategy(ABC):
    """Lớp trừu tượng cho tất cả chiến lược Prompting."""

    @abstractmethod
    def build_system_prompt(self) -> str:
        """Tạo system instruction đóng khung luật pháp và schema."""
        pass

    @abstractmethod
    def build_user_prompt(self, payload: ContentPayload) -> str:
        """Tạo prompt đưa nội dung đầu vào cho LLM."""
        pass

    @property
    @abstractmethod
    def strategy_name(self) -> str:
        """Tên chiến lược để ghi log và benchmark."""
        pass