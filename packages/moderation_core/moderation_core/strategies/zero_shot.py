import json
from moderation_core.strategies.base.py import BasePromptStrategy
from moderation_core.schemas import ContentPayload
from moderation_core.policies.cyber_laws import CYBER_POLICY_REGISTRY


class ZeroShotStrategy(BasePromptStrategy):
    @property
    def strategy_name(self) -> str:
        return "zero_shot"

    def build_system_prompt(self) -> str:
        policies_dump = json.dumps(CYBER_POLICY_REGISTRY, ensure_ascii=False, indent=2)
        return (
            "Bạn là trợ lý AI chuyên gia kiểm duyệt nội dung theo Pháp luật Việt Nam.\n"
            "Nhiệm vụ của bạn là kiểm tra văn bản đầu vào và đối chiếu với danh mục vi phạm sau:\n"
            f"{policies_dump}\n\n"
            "Yêu cầu:\n"
            "1. Phân định rõ ranh giới: Hành chính (ADMINISTRATIVE) vs Hình sự (CRIMINAL) vs An toàn (SAFE).\n"
            "2. Trả kết quả DUY NHẤT dưới dạng JSON hợp lệ tuân thủ định dạng ModerationResult."
        )

    def build_user_prompt(self, payload: ContentPayload) -> str:
        return (
            f"Ngữ cảnh xuất bản: {payload.context_type}\n"
            f"Nội dung cần thẩm định:\n\"\"\"{payload.text}\"\"\"\n\n"
            "Hãy phân tích và trả về kết quả JSON."
        )