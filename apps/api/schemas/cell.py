from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, Literal, Optional
import uuid
from pydantic import BaseModel, ConfigDict, Field


StrategyLiteral = Literal["zero_shot", "few_shot", "cot"]
InputTypeLiteral = Literal["TEXT", "AUDIO"]
ContextTypeLiteral = Literal["post", "comment", "livestream_chat", "ad_voiceover", "video_script"]


class CellCreateRequest(BaseModel):
    order_index: Optional[int] = Field(default=None, ge=0)
    input_type: InputTypeLiteral = "TEXT"
    context_type: ContextTypeLiteral = "post"
    content_text: Optional[str] = Field(default=None, min_length=1)
    strategy_name: Optional[StrategyLiteral] = None


class CellUpdateRequest(BaseModel):
    order_index: Optional[int] = Field(default=None, ge=0)
    context_type: Optional[ContextTypeLiteral] = None
    content_text: Optional[str] = Field(default=None, min_length=1)
    strategy_name: Optional[StrategyLiteral] = None


class CellRunRequest(BaseModel):
    strategy_name: Optional[StrategyLiteral] = None
    model_name: Optional[str] = None
    force_rerun: bool = Field(
        default=False,
        description="Nếu True, bỏ qua evaluation_cache và gọi lại LLM trực tiếp",
    )
    mask_pii: Optional[bool] = Field(
        default=None,
        description="Bật/tắt che mờ PII trước khi gửi LLM (mặc định theo cấu hình hệ thống)",
    )


class CellResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    report_id: uuid.UUID
    order_index: int
    input_type: str
    context_type: str
    content_text: Optional[str]
    storage_uri: Optional[str]
    content_hash: Optional[str]
    strategy_name: str
    status: str
    max_severity: Optional[str]
    result_payload: Optional[Dict[str, Any]]
    cost_usd: Decimal
    error_message: Optional[str]
    created_at: datetime
    updated_at: datetime


class CellEnqueueResponse(BaseModel):
    cell_id: uuid.UUID
    report_id: uuid.UUID
    status: str
    task_id: Optional[str] = None
    message: str