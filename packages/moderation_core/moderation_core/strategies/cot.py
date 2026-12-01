from moderation_core.policies.cyber_laws import get_formatted_policy_context
from moderation_core.schemas import ContentPayload
from moderation_core.strategies.base import BasePromptStrategy, OUTPUT_SCHEMA_CONTRACT


class ChainOfThoughtStrategy(BasePromptStrategy):
    @property
    def strategy_name(self) -> str:
        return "cot"

    def build_system_prompt(self) -> str:
        laws_str = get_formatted_policy_context()
        return (
            "Bạn là thẩm tra viên pháp lý số cao cấp tại Việt Nam. Hãy thẩm định nội dung theo quy trình Chain-of-Thought 4 bước:\n"
            "Bước 1 (Trích xuất ngữ nghĩa & mục đích): Xác định chủ thể, hành vi, bối cảnh giao tiếp (chia sẻ cá nhân, trích dẫn báo chí đính chính, phản biện xây dựng, chào bán quảng cáo, công kích hay kích động).\n"
            "Bước 2 (Đối chiếu ranh giới Hợp pháp vs Vi phạm): Kiểm tra kỹ trường 'legal_boundary' trong bộ quy tắc. Loại trừ các trường hợp hợp pháp như cảm nhận cá nhân thuần túy, dẫn nguồn chính thống để bác bỏ tin giả, giáo dục y khoa, hoặc tự công khai SĐT kinh doanh của chính mình.\n"
            "Bước 3 (Phân định ngưỡng Hành chính vs Hình sự): Nếu có vi phạm, xác định thuộc nhóm xử phạt hành chính (Nghị định 15/2020/NĐ-CP, Nghị định 38/2021/NĐ-CP) hay đạt ngưỡng hình sự hóa theo BLHS 2015 (chống phá Nhà nước, lừa đảo >= 2 triệu, mua bán dữ liệu lớn/thiệt hại >= 100 triệu, xâm hại trẻ em, vu khống có tổ chức gây hậu quả nghiêm trọng).\n"
            "Bước 4 (Kết xuất JSON chuẩn hóa): Điền lập luận từng bước vào 'analysis_summary' và 'reasoning' của từng vi phạm.\n\n"
            f"Bộ quy tắc pháp luật áp dụng:\n{laws_str}\n\n"
            f"{OUTPUT_SCHEMA_CONTRACT}"
        )

    def build_user_prompt(self, payload: ContentPayload) -> str:
        return (
            f"Ngữ cảnh: {payload.context_type}\n"
            f"Văn bản: \"\"\"{payload.text}\"\"\"\n\n"
            "Hãy thực hiện suy luận từng bước (CoT) và trả về JSON thỏa mãn cấu trúc ModerationResult."
        )