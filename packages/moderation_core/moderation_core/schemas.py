from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ViolationSeverity(str, Enum):
    SAFE = "SAFE"
    ADMINISTRATIVE = "ADMINISTRATIVE"  # Xử phạt hành chính
    CRIMINAL = "CRIMINAL"              # Xử lý hình sự


class ViolationCategory(str, Enum):
    SAFE = "SAFE"
    # Nhóm vi phạm hành chính (5 nhóm)
    VIOLATION_ADMIN_FAKE_NEWS = "VIOLATION_ADMIN_FAKE_NEWS"
    VIOLATION_ADMIN_DEFAMATION_INSULT = "VIOLATION_ADMIN_DEFAMATION_INSULT"
    VIOLATION_ADMIN_PRIVACY_LEAK = "VIOLATION_ADMIN_PRIVACY_LEAK"
    VIOLATION_ADMIN_OBSCENE_VIOLENCE = "VIOLATION_ADMIN_OBSCENE_VIOLENCE"
    VIOLATION_ADMIN_ADVERTISING = "VIOLATION_ADMIN_ADVERTISING"

    # Nhóm vi phạm hình sự (6 nhóm)
    CRIME_NATIONAL_SECURITY = "CRIME_NATIONAL_SECURITY"
    CRIME_DEFAMATION_HUMILIATION = "CRIME_DEFAMATION_HUMILIATION"
    CRIME_ILLEGAL_INFO_NETWORK = "CRIME_ILLEGAL_INFO_NETWORK"
    CRIME_OBSCENE_DISTRIBUTION = "CRIME_OBSCENE_DISTRIBUTION"
    CRIME_ABUSE_FREEDOM_DEMOCRACY = "CRIME_ABUSE_FREEDOM_DEMOCRACY"
    CRIME_FRAUD_DECEPTION = "CRIME_FRAUD_DECEPTION"


class SuggestedAction(str, Enum):
    ALLOW = "ALLOW"
    WARNING_BANNER = "WARNING_BANNER"
    AGE_GATE_18 = "AGE_GATE_18"
    ESCALATE_HUMAN_REVIEW = "ESCALATE_HUMAN_REVIEW"
    BLOCK_AND_REPORT = "BLOCK_AND_REPORT"


class ViolationDetail(BaseModel):
    category: ViolationCategory = Field(..., description="Mã nhóm cờ vi phạm")
    severity: ViolationSeverity = Field(..., description="Mức độ nghiêm trọng")
    legal_reference: str = Field(..., description="Căn cứ điều khoản luật áp dụng")
    flagged_snippets: List[str] = Field(
        default_factory=list, description="Đoạn văn bản/lời thoại vi phạm trực tiếp"
    )
    reasoning: str = Field(..., description="Phân tích ngữ cảnh và lý do kết luận vi phạm")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Độ tin cậy của mô hình (0.0 đến 1.0)")


class TokenUsage(BaseModel):
    prompt_tokens: int = Field(default=0, ge=0, description="Số token đầu vào")
    completion_tokens: int = Field(default=0, ge=0, description="Số token đầu ra")
    total_tokens: int = Field(default=0, ge=0, description="Tổng số token tiêu thụ")
    estimated_cost_usd: float = Field(default=0.0, ge=0.0, description="Chi phí ước tính (USD)")


class ModerationResult(BaseModel):
    is_violation: bool = Field(..., description="Xác định nội dung có vi phạm pháp luật hay không")
    max_severity: ViolationSeverity = Field(
        default=ViolationSeverity.SAFE, description="Mức độ vi phạm cao nhất"
    )
    violations: List[ViolationDetail] = Field(
        default_factory=list, description="Danh sách các vi phạm phát hiện được"
    )
    suggested_action: str = Field(
        default=SuggestedAction.ALLOW.value,
        description="Đề xuất hành động: ALLOW, WARNING_BANNER, AGE_GATE_18, ESCALATE_HUMAN_REVIEW, BLOCK_AND_REPORT",
    )
    reasoning_steps: Optional[Dict[str, Any]] = Field(
        default=None, description="Các bước suy luận trung gian (CoT reasoning-first)"
    )
    analysis_summary: Optional[str] = Field(
        default=None, description="Tóm tắt lập luận kiểm duyệt tổng thể (hữu ích cho cả nội dung SAFE)"
    )
    processing_time_ms: Optional[float] = Field(default=None, description="Thời gian xử lý (ms)")
    token_usage: TokenUsage = Field(default_factory=TokenUsage, description="Thống kê token và chi phí")
    model_used: Optional[str] = Field(default=None, description="Tên mô hình LLM thực thi")
    strategy_used: Optional[str] = Field(default=None, description="Chiến lược Prompt áp dụng")
    prompt_version: str = Field(default="v1.0", description="Phiên bản bộ Prompt")
    policy_version: str = Field(default="2026.1.0", description="Phiên bản bộ quy chuẩn pháp lý")


class ContentPayload(BaseModel):
    text: str = Field(..., description="Văn bản cần kiểm duyệt (hoặc kết quả sau STT)")
    context_type: str = Field(
        default="post",
        description="Ngữ cảnh: post, comment, livestream_chat, ad_voiceover, video_script",
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Metadata bổ sung: user_id, audio_duration, v.v."
    )