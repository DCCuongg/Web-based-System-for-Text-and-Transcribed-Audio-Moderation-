from datetime import datetime
from typing import List, Optional
import uuid
from pydantic import BaseModel, ConfigDict, Field

from apps.api.schemas.cell import CellResponse, StrategyLiteral


class ReportCreateRequest(BaseModel):
    title: str = Field(default="Báo cáo kiểm duyệt mới", min_length=1, max_length=255)
    default_strategy: StrategyLiteral = "cot"


class ReportUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    default_strategy: Optional[StrategyLiteral] = None


class ReportSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    title: str
    default_strategy: str
    cell_count: int = 0
    violation_count: int = 0
    created_at: datetime
    updated_at: datetime


class ReportDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    title: str
    default_strategy: str
    created_at: datetime
    updated_at: datetime
    cells: List[CellResponse] = Field(default_factory=list)


class ReportRunResponse(BaseModel):
    report_id: uuid.UUID
    queued_count: int
    cell_ids: List[uuid.UUID]
    message: str