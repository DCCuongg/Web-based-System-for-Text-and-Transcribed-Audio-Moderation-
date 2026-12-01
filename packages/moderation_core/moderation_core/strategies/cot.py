from moderation_core.strategies.base import BasePromptStrategy
from moderation_core.schemas import ContentPayload
from moderation_core.policies.cyber_laws import CYBER_POLICY_REGISTRY
import json


class ChainOfThoughtStrategy(BasePromptStrategy):
    @property
    def strategy_name(self) -> str:
        return "cot"

    def build_system_prompt(self) -> str:
        laws_str = json.dumps(CYBER_POLICY_REGISTRY, ensure_ascii=False, indent=2)
        return (
            "Bạn là thẩm tra viên pháp lý số cao cấp. Bạn đánh giá nội dung mạng xã hội Việt Nam dựa trên quy trình Chain-of-Thought:\n"
            "Bước 1: Trích xuất các thực thể, câu khẳng định, mục đích giao tiếp (bày tỏ cảm nghĩ, bán hàng, kích động, công kích).\n"
            "Bước 2: Đối chiếu ranh giới hợp pháp vs vi phạm. Xác định xem nội dung có nguồn chính thống hay mang tính bịa đặt, bôi nhọ, vi phạm dữ liệu cá nhân.\n"
            "Bước 3: Đánh giá ngưỡng cấu thành: Là vi phạm hành chính (Nghị định 15/2020/NĐ-CP) hay đạt ngưỡng hình sự hóa (BLHS 2015: hậu quả nghiêm trọng, tái phạm, có tổ chức, số tiền lớn).\n"
            "Bước 4: Tổng hợp vào JSON Schema chuẩn của ModerationResult.\n\n"
            f"Bộ quy tắc pháp luật áp dụng:\n{laws_str}"
        )

    def build_user_prompt(self, payload: ContentPayload) -> str:
        return (
            f"Ngữ cảnh: {payload.context_type}\n"
            f"Văn bản: \"\"\"{payload.text}\"\"\"\n\n"
            "Hãy thực hiện suy luận từng bước (CoT) trong trường 'reasoning' của từng vi phạm "
            "và trả về JSON thỏa mãn cấu trúc ModerationResult."
        )