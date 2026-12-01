from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
import uuid

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from apps.api.core.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False, default="USER")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    budget_limit_usd: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 4), nullable=True, default=Decimal("1.0000"))
    budget_used_usd: Mapped[Decimal] = mapped_column(Numeric(12, 8), nullable=False, default=Decimal("0"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    reports: Mapped[List["Report"]] = relationship(
        "Report", back_populates="owner", cascade="all, delete-orphan"
    )


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False, default="Báo cáo kiểm duyệt mới")
    default_strategy: Mapped[str] = mapped_column(String(32), nullable=False, default="cot")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    owner: Mapped["User"] = relationship("User", back_populates="reports")
    cells: Mapped[List["EvaluationCell"]] = relationship(
        "EvaluationCell",
        back_populates="report",
        cascade="all, delete-orphan",
        order_by="EvaluationCell.order_index",
    )


class EvaluationCell(Base):
    __tablename__ = "evaluation_cells"
    __table_args__ = (
        CheckConstraint("content_text IS NOT NULL OR storage_uri IS NOT NULL", name="chk_cell_has_input"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reports.id", ondelete="CASCADE"), nullable=False
    )
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    input_type: Mapped[str] = mapped_column(String(16), nullable=False, default="TEXT")
    context_type: Mapped[str] = mapped_column(String(32), nullable=False, default="post")
    content_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    storage_uri: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    content_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    strategy_name: Mapped[str] = mapped_column(String(32), nullable=False, default="cot")
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="IDLE")
    max_severity: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    result_payload: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONB, nullable=True)
    cost_usd: Mapped[Decimal] = mapped_column(Numeric(12, 8), nullable=False, default=Decimal("0"))
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    report: Mapped["Report"] = relationship("Report", back_populates="cells")


class EvaluationCache(Base):
    __tablename__ = "evaluation_cache"

    cache_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    result_payload: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False)
    model_used: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    hit_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)