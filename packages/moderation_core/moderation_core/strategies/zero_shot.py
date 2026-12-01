from moderation_core.policies.cyber_laws import get_formatted_policy_context
from moderation_core.schemas import ContentPayload
from moderation_core.strategies.base import BasePromptStrategy, OUTPUT_SCHEMA_CONTRACT


class ZeroShotStrategy(BasePromptStrategy):
    @property
    def strategy_name(self) -> str:
        return "zero_shot"

    def build_system_prompt(self) -> str:
        policies_dump = get_formatted_policy_context()
        return (
            "Bạn là chuyên gia AI kiểm duyệt nội dung số theo Pháp luật Việt Nam "
            "(Luật An ninh mạng 2018, Nghị định 15/2020/NĐ-CP, Nghị định 147/2024/NĐ-CP, Luật Quảng cáo 2012, BLHS 2015).\n"
            "Hãy đối chiếu nội dung đầu vào với bộ quy chuẩn pháp lý sau, chú ý kỹ trường 'legal_boundary' để tránh bắt nhầm nội dung hợp pháp:\n\n"
            f"{policies_dump}\n\n"
            f"{OUTPUT_SCHEMA_CONTRACT}"
        )

    def build_user_prompt(self, payload: ContentPayload) -> str:
        return (
            f"Ngữ cảnh xuất bản: {payload.context_type}\n"
            f"Nội dung cần thẩm định:\n\"\"\"{payload.text}\"\"\"\n\n"
            "Hãy phân tích và trả về kết quả JSON theo đúng cấu trúc quy định."
        )