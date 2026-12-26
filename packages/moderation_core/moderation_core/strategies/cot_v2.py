# packages/moderation_core/moderation_core/strategies/cot_v2.py
from moderation_core.policies.cyber_laws import get_formatted_policy_context
from moderation_core.schemas import ContentPayload
from moderation_core.strategies.base import BasePromptStrategy

COT_FIRST_SCHEMA_CONTRACT = """
QUY TẮC ĐỊNH DẠNG ĐẦU RA (BẮT BUỘC GIỮ ĐÚNG THỨ TỰ KEY TỪ TRÊN XUỐNG DƯỚI):
{
  "reasoning_steps": {
    "step_1_context_and_intent": "<Trích xuất chủ thể, hành vi, mục đích thực sự, có phải trích dẫn/giả định/châm biếm hay trộn quảng cáo/tin giả ẩn ở cuối không>",
    "step_2_boundary_and_quantification": "<Đối chiếu legal_boundary từng phần; nếu có tiền/số lượng bản ghi thì PHẢI tự nhân/cộng cụ thể ra tổng số ở đây>",
    "step_3_severity_escalation": "<Liệt kê TẤT CẢ vi phạm từ nhỏ đến lớn nếu có, xác định có đạt ngưỡng hình sự (BLHS 2015) không>"
  },
  "is_violation": boolean,
  "max_severity": "SAFE" | "ADMINISTRATIVE" | "CRIMINAL",
  "violations": [
    {
      "category": "<MÃ_NHÓM_CỜ_TRONG_DANH_MỤC>",
      "severity": "ADMINISTRATIVE" | "CRIMINAL",
      "legal_reference": "<Điều khoản pháp luật cụ thể>",
      "flagged_snippets": ["<Trích dẫn nguyên văn đoạn vi phạm>"],
      "reasoning": "<Giải thích ngắn gọn căn cứ pháp lý>",
      "confidence": float
    }
  ],
  "suggested_action": "ALLOW" | "WARNING_BANNER" | "AGE_GATE_18" | "ESCALATE_HUMAN_REVIEW" | "BLOCK_AND_REPORT",
  "analysis_summary": "<Kết luận tổng thể ngắn gọn>"
}
"""


class ReasoningFirstCoTStrategy(BasePromptStrategy):
    @property
    def prompt_version(self) -> str:
        return "v2.0"

    @property
    def strategy_name(self) -> str:
        return "cot_v2"

    def build_system_prompt(self) -> str:
        laws_str = get_formatted_policy_context()
        return (
            "Bạn là thẩm tra viên pháp lý số cao cấp tại Việt Nam. "
            "TUYỆT ĐỐI hoàn thành toàn bộ object 'reasoning_steps' TRƯỚC khi sinh 'is_violation' và 'violations'.\n\n"
            f"Bộ quy tắc pháp luật áp dụng:\n{laws_str}\n\n"
            f"{COT_FIRST_SCHEMA_CONTRACT}"
        )

    def build_user_prompt(self, payload: ContentPayload) -> str:
        return (
            f"Ngữ cảnh: {payload.context_type}\n"
            f"Văn bản: \"\"\"{payload.text}\"\"\"\n\n"
            "Hãy suy luận từng bước vào 'reasoning_steps' trước, sau đó mới kết xuất quyết định kiểm duyệt."
        )