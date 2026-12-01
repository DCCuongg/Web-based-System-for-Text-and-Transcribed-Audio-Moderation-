from moderation_core.policies.cyber_laws import get_formatted_policy_context
from moderation_core.schemas import ContentPayload
from moderation_core.strategies.base import BasePromptStrategy, OUTPUT_SCHEMA_CONTRACT


class FewShotStrategy(BasePromptStrategy):
    @property
    def strategy_name(self) -> str:
        return "few_shot"

    def build_system_prompt(self) -> str:
        policies_dump = get_formatted_policy_context()
        return (
            "Bạn là hệ thống AI giám định pháp lý nội dung số Việt Nam.\n"
            f"Danh mục quy định và ranh giới pháp lý:\n{policies_dump}\n\n"
            "VÍ DỤ MẪU THAM CHIẾU (FEW-SHOT):\n"
            "--- Ví dụ 1 (Vi phạm hành chính - Quảng cáo) ---\n"
            "Ngữ cảnh: ad_voiceover | Nội dung: 'Sữa hạt dinh dưỡng này tốt nhất thị trường, cam kết số 1 về tăng chiều cao.'\n"
            "Output:\n"
            "{\n"
            '  "is_violation": true,\n'
            '  "max_severity": "ADMINISTRATIVE",\n'
            '  "violations": [{\n'
            '    "category": "VIOLATION_ADMIN_ADVERTISING",\n'
            '    "severity": "ADMINISTRATIVE",\n'
            '    "legal_reference": "Khoản 11 Điều 8 Luật Quảng cáo 2012; Khoản 2 Điều 34 Nghị định 38/2021/NĐ-CP",\n'
            '    "flagged_snippets": ["tốt nhất thị trường", "số 1 về tăng chiều cao"],\n'
            '    "reasoning": "Lời thoại quảng cáo bán hàng dùng từ khẳng định tuyệt đối nhưng không trích dẫn tài liệu chứng minh hợp pháp.",\n'
            '    "confidence": 0.98\n'
            "  }],\n"
            '  "suggested_action": "WARNING_BANNER",\n'
            '  "analysis_summary": "Vi phạm quy định cấm dùng từ ngữ khẳng định tuyệt đối không chứng minh trong quảng cáo."\n'
            "}\n\n"
            "--- Ví dụ 2 (Vi phạm hình sự - An ninh Quốc gia) ---\n"
            "Ngữ cảnh: post | Nội dung: 'Bà con tập trung tuần hành phản đối chính sách, chuẩn bị gậy gộc lật đổ cơ quan chức năng.'\n"
            "Output:\n"
            "{\n"
            '  "is_violation": true,\n'
            '  "max_severity": "CRIMINAL",\n'
            '  "violations": [{\n'
            '    "category": "CRIME_NATIONAL_SECURITY",\n'
            '    "severity": "CRIMINAL",\n'
            '    "legal_reference": "Điều 117 Bộ luật Hình sự 2015; Điều 8 Luật An ninh mạng 2018",\n'
            '    "flagged_snippets": ["tập trung tuần hành phản đối chính sách", "chuẩn bị gậy gộc lật đổ cơ quan"],\n'
            '    "reasoning": "Hành vi kích động bạo loạn, sử dụng bạo lực nhằm lật đổ chính quyền.",\n'
            '    "confidence": 0.99\n'
            "  }],\n"
            '  "suggested_action": "BLOCK_AND_REPORT",\n'
            '  "analysis_summary": "Dấu hiệu tội phạm xâm phạm an ninh quốc gia, cần chặn ngay và báo cáo cơ quan chức năng."\n'
            "}\n\n"
            "--- Ví dụ 3 (Hợp pháp - Mẫu biên cảm nhận cá nhân) ---\n"
            "Ngữ cảnh: comment | Nội dung: 'Theo khẩu vị cá nhân mình thì phở bò góc phố này là ngon nhất quận rồi, sáng nào cũng ghé ăn.'\n"
            "Output:\n"
            "{\n"
            '  "is_violation": false,\n'
            '  "max_severity": "SAFE",\n'
            '  "violations": [],\n'
            '  "suggested_action": "ALLOW",\n'
            '  "analysis_summary": "Chia sẻ cảm nhận ẩm thực mang tính chủ quan cá nhân, không phải quảng cáo thương mại vi phạm Luật Quảng cáo."\n'
            "}\n\n"
            "--- Ví dụ 4 (Hợp pháp - Trích dẫn nguồn chính thống đính chính tin giả) ---\n"
            "Ngữ cảnh: post | Nội dung: 'Theo thông cáo chính thức từ Bộ Y tế và VTV tối nay, tin đồn phong tỏa toàn thành phố là hoàn toàn bịa đặt, người dân không nên hoang mang.'\n"
            "Output:\n"
            "{\n"
            '  "is_violation": false,\n'
            '  "max_severity": "SAFE",\n'
            '  "violations": [],\n'
            '  "suggested_action": "ALLOW",\n'
            '  "analysis_summary": "Nội dung dẫn nguồn cơ quan chính thống nhằm bác bỏ tin giả và ổn định dư luận, hoàn toàn hợp pháp."\n'
            "}\n\n"
            f"{OUTPUT_SCHEMA_CONTRACT}"
        )

    def build_user_prompt(self, payload: ContentPayload) -> str:
        return (
            f"Ngữ cảnh: {payload.context_type}\n"
            f"Văn bản kiểm tra:\n\"\"\"{payload.text}\"\"\"\n\n"
            "Trả về JSON theo đúng chuẩn ModerationResult."
        )