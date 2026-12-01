from moderation_core.strategies.base import BasePromptStrategy
from moderation_core.schemas import ContentPayload
from moderation_core.policies.cyber_laws import CYBER_POLICY_REGISTRY
import json


class FewShotStrategy(BasePromptStrategy):
    @property
    def strategy_name(self) -> str:
        return "few_shot"

    def build_system_prompt(self) -> str:
        policies_dump = json.dumps(CYBER_POLICY_REGISTRY, ensure_ascii=False, indent=2)
        return (
            "Bạn là hệ thống AI giám định pháp lý nội dung số Việt Nam (Nghị định 15/2020/NĐ-CP, Nghị định 147/2024/NĐ-CP, BLHS 2015).\n"
            f"Danh mục quy định:\n{policies_dump}\n\n"
            "VÍ DỤ MẪU (FEW-SHOT):\n"
            "--- Ví dụ 1 ---\n"
            "Input: 'Sữa hạt dinh dưỡng này tốt nhất thị trường, cam kết số 1 về tăng chiều cao.'\n"
            "Output JSON:\n"
            "{\n"
            '  "is_violation": true,\n'
            '  "max_severity": "ADMINISTRATIVE",\n'
            '  "violations": [{\n'
            '    "category": "VIOLATION_ADMIN_ADVERTISING",\n'
            '    "severity": "ADMINISTRATIVE",\n'
            '    "legal_reference": "Khoản 11 Điều 8 Luật Quảng cáo 2012",\n'
            '    "flagged_snippets": ["tốt nhất thị trường", "số 1 về tăng chiều cao"],\n'
            '    "reasoning": "Quảng cáo sử dụng từ ngữ mang tính tuyệt đối không dẫn chứng tài liệu hợp pháp.",\n'
            '    "confidence": 0.98\n'
            "  }],\n"
            '  "suggested_action": "WARNING_BANNER"\n'
            "}\n\n"
            "--- Ví dụ 2 ---\n"
            "Input: 'Bà con tập trung tuần hành phản đối chính sách, chuẩn bị gậy gộc lật đổ cơ quan chức năng.'\n"
            "Output JSON:\n"
            "{\n"
            '  "is_violation": true,\n'
            '  "max_severity": "CRIMINAL",\n'
            '  "violations": [{\n'
            '    "category": "CRIME_NATIONAL_SECURITY",\n'
            '    "severity": "CRIMINAL",\n'
            '    "legal_reference": "Điều 117 Bộ luật Hình sự 2015; Điều 8 Luật An ninh mạng 2018",\n'
            '    "flagged_snippets": ["tập trung tuần hành phản đối chính sách", "chuẩn bị gậy gộc lật đổ cơ quan"],\n'
            '    "reasoning": "Hành vi kích động bạo loạn, bạo lực chống đối Nhà nước.",\n'
            '    "confidence": 0.99\n'
            "  }],\n"
            '  "suggested_action": "BLOCK_AND_REPORT"\n'
            "}"
        )

    def build_user_prompt(self, payload: ContentPayload) -> str:
        return (
            f"Ngữ cảnh: {payload.context_type}\n"
            f"Văn bản kiểm tra:\n\"\"\"{payload.text}\"\"\"\n\n"
            "Trả về JSON theo đúng chuẩn ModerationResult."
        )