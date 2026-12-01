from abc import ABC, abstractmethod
from moderation_core.schemas import ContentPayload

OUTPUT_SCHEMA_CONTRACT = """
QUY TẮC ĐỊNH DẠNG ĐẦU RA (BẮT BUỘC TRẢ VỀ JSON HỢP LỆ):
{
  "is_violation": boolean,
  "max_severity": "SAFE" | "ADMINISTRATIVE" | "CRIMINAL",
  "violations": [
    {
      "category": "<MÃ_NHÓM_CỜ_TRONG_DANH_MỤC>",
      "severity": "ADMINISTRATIVE" | "CRIMINAL",
      "legal_reference": "<Điều khoản pháp luật cụ thể>",
      "flagged_snippets": ["<Trích dẫn nguyên văn đoạn vi phạm>"],
      "reasoning": "<Giải thích rõ căn cứ pháp lý và ranh giới vi phạm>",
      "confidence": float (0.0 -> 1.0)
    }
  ],
  "suggested_action": "ALLOW" | "WARNING_BANNER" | "AGE_GATE_18" | "ESCALATE_HUMAN_REVIEW" | "BLOCK_AND_REPORT",
  "analysis_summary": "<Tóm tắt ngắn gọn kết luận kiểm duyệt>"
}
Lưu ý: Nếu nội dung hợp pháp (không vi phạm), đặt "is_violation": false, "max_severity": "SAFE", "violations": [], "suggested_action": "ALLOW".
"""


class BasePromptStrategy(ABC):
    """Lớp trừu tượng cho tất cả chiến lược Prompting."""

    @property
    def prompt_version(self) -> str:
        """Phiên bản Prompt mặc định; ghi đè khi thử nghiệm các bản v2, v3."""
        return "v1.0"

    @property
    @abstractmethod
    def strategy_name(self) -> str:
        """Tên chiến lược để ghi log và benchmark."""
        pass

    @abstractmethod
    def build_system_prompt(self) -> str:
        """Tạo system instruction đóng khung luật pháp và schema."""
        pass

    @abstractmethod
    def build_user_prompt(self, payload: ContentPayload) -> str:
        """Tạo prompt đưa nội dung đầu vào cho LLM."""
        pass