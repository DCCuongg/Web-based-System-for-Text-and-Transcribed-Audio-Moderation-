import asyncio
import csv
import io
import json
from typing import AsyncGenerator, List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response, StreamingResponse
import redis.asyncio as aioredis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from apps.api.core.config import get_settings
from apps.api.core.database import get_db
from apps.api.core.rate_limit import enforce_moderation_rate_limit
from apps.api.core.security import get_current_user
from apps.api.models.domain import EvaluationCell, Report, User
from apps.api.schemas.cell import CellResponse, CellRunRequest
from apps.api.schemas.report import (
    ReportCreateRequest,
    ReportDetailResponse,
    ReportRunResponse,
    ReportSummaryResponse,
    ReportUpdateRequest,
)
from apps.api.services.moderation_service import publish_report_event, report_channel_name
from apps.api.worker import run_cell_moderation_task

router = APIRouter(prefix="/api/v1/reports", tags=["Reports"])
settings = get_settings()


async def _get_user_report(
    report_id: uuid.UUID, current_user: User, db: AsyncSession, load_cells: bool = False
) -> Report:
    stmt = select(Report).where(Report.id == report_id)
    if load_cells:
        stmt = stmt.options(selectinload(Report.cells))
    result = await db.execute(stmt)
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy báo cáo.")
    if report.user_id != current_user.id and current_user.role != "ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Không có quyền truy cập báo cáo này.")
    return report


@router.get("", response_model=List[ReportSummaryResponse])
async def list_reports(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(Report)
        .options(selectinload(Report.cells))
        .where(Report.user_id == current_user.id)
        .order_by(Report.updated_at.desc())
    )
    result = await db.execute(stmt)
    reports = result.scalars().all()

    summaries: List[ReportSummaryResponse] = []
    for r in reports:
        viol_count = sum(1 for c in r.cells if c.max_severity in ("ADMINISTRATIVE", "CRIMINAL"))
        summaries.append(
            ReportSummaryResponse(
                id=r.id,
                user_id=r.user_id,
                title=r.title,
                default_strategy=r.default_strategy,
                cell_count=len(r.cells),
                violation_count=viol_count,
                created_at=r.created_at,
                updated_at=r.updated_at,
            )
        )
    return summaries


@router.post("", response_model=ReportDetailResponse, status_code=status.HTTP_201_CREATED)
async def create_report(
    payload: ReportCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    report = Report(
        user_id=current_user.id,
        title=payload.title.strip(),
        default_strategy=payload.default_strategy,
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)
    return ReportDetailResponse(
        id=report.id,
        user_id=report.user_id,
        title=report.title,
        default_strategy=report.default_strategy,
        created_at=report.created_at,
        updated_at=report.updated_at,
        cells=[],
    )


@router.get("/{report_id}", response_model=ReportDetailResponse)
async def get_report_detail(
    report_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    report = await _get_user_report(report_id, current_user, db, load_cells=True)
    return ReportDetailResponse.model_validate(report)


@router.patch("/{report_id}", response_model=ReportDetailResponse)
async def update_report(
    report_id: uuid.UUID,
    payload: ReportUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    report = await _get_user_report(report_id, current_user, db, load_cells=True)
    if payload.title is not None:
        report.title = payload.title.strip()
    if payload.default_strategy is not None:
        report.default_strategy = payload.default_strategy
    await db.commit()
    await db.refresh(report)
    return ReportDetailResponse.model_validate(report)


@router.delete("/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_report(
    report_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    report = await _get_user_report(report_id, current_user, db)
    await db.delete(report)
    await db.commit()


@router.post(
    "/{report_id}/run",
    response_model=ReportRunResponse,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(enforce_moderation_rate_limit)],
)
async def run_all_cells_in_report(
    report_id: uuid.UUID,
    payload: Optional[CellRunRequest] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.budget_limit_usd is not None and current_user.budget_used_usd >= current_user.budget_limit_usd:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Tài khoản đã hết hạn mức ngân sách kiểm duyệt.",
        )

    report = await _get_user_report(report_id, current_user, db, load_cells=True)
    req = payload or CellRunRequest()
    queued_ids: List[uuid.UUID] = []

    for cell in report.cells:
        if cell.status == "RUNNING":
            continue
        cell.status = "RUNNING"
        cell.error_message = None
        if req.strategy_name:
            cell.strategy_name = req.strategy_name
        queued_ids.append(cell.id)

    await db.commit()

    for cid in queued_ids:
        publish_report_event(report.id, "cell_status", {"cell_id": str(cid), "status": "RUNNING"})
        run_cell_moderation_task.delay(
            cell_id=str(cid),
            strategy_override=req.strategy_name,
            model_override=req.model_name,
            force_rerun=req.force_rerun,
            mask_pii_override=req.mask_pii,
        )

    return ReportRunResponse(
        report_id=report.id,
        queued_count=len(queued_ids),
        cell_ids=queued_ids,
        message=f"Đã đẩy {len(queued_ids)} ô kiểm duyệt vào hàng đợi xử lý bất đồng bộ.",
    )


@router.get("/{report_id}/stream")
async def stream_report_events(
    report_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Server-Sent Events (SSE) đẩy tiến độ kiểm duyệt từng ô theo thời gian thực."""
    report = await _get_user_report(report_id, current_user, db, load_cells=True)
    initial_cells = [
        CellResponse.model_validate(c).model_dump(mode="json")
        for c in report.cells
    ]

    async def event_generator() -> AsyncGenerator[str, None]:
        init_msg = json.dumps(
            {"event": "init", "report_id": str(report.id), "cells": initial_cells},
            ensure_ascii=False,
        )
        yield f"data: {init_msg}\n\n"

        r = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
        pubsub = r.pubsub()
        await pubsub.subscribe(report_channel_name(report.id))
        try:
            while True:
                msg = await pubsub.get_message(ignore_subscribe_messages=True, timeout=15.0)
                if msg and msg.get("type") == "message":
                    yield f"data: {msg['data']}\n\n"
                else:
                    yield ": keepalive\n\n"
                    await asyncio.sleep(0.1)
        finally:
            await pubsub.unsubscribe(report_channel_name(report.id))
            await pubsub.close()
            await r.close()

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


def _build_minimal_pdf(lines: List[str]) -> bytes:
    """Sinh tệp PDF 1.4 chuẩn không phụ thuộc thư viện ngoài để xuất báo cáo nhanh."""
    safe_lines = [
        line.encode("ascii", "replace").decode("ascii").replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        for line in lines[:48]
    ]
    text_ops = ["BT", "/F1 10 Tf", "50 780 Td", "14 TL"]
    for idx, line in enumerate(safe_lines):
        if idx == 0:
            text_ops.append(f"({line}) Tj")
        else:
            text_ops.append(f"T* ({line}) Tj")
    text_ops.append("ET")
    stream_data = "\n".join(text_ops).encode("ascii")

    objects = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n",
        f"4 0 obj << /Length {len(stream_data)} >> stream\n".encode("ascii") + stream_data + b"\nendstream endobj\n",
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
    ]
    header = b"%PDF-1.4\n"
    offsets = []
    body = bytearray()
    for obj in objects:
        offsets.append(len(header) + len(body))
        body.extend(obj)

    xref_pos = len(header) + len(body)
    xref = [f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii")]
    for off in offsets:
        xref.append(f"{off:010d} 00000 n \n".encode("ascii"))
    trailer = (
        f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n"
    ).encode("ascii")
    return header + bytes(body) + b"".join(xref) + trailer


@router.get("/{report_id}/export")
async def export_report(
    report_id: uuid.UUID,
    format: str = Query(default="csv", pattern="^(csv|json|pdf)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Xuất báo cáo tổng hợp định dạng CSV, JSON hoặc PDF."""
    report = await _get_user_report(report_id, current_user, db, load_cells=True)

    if format == "json":
        data = ReportDetailResponse.model_validate(report).model_dump(mode="json")
        return Response(
            content=json.dumps(data, ensure_ascii=False, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="report_{report.id}.json"'},
        )

    if format == "pdf":
        lines = [
            f"AI CONTENT MODERATION REPORT: {report.title}",
            f"Report ID: {report.id} | Strategy: {report.default_strategy}",
            "-" * 72,
        ]
        for idx, c in enumerate(report.cells, start=1):
            sev = c.max_severity or c.status
            summary = (c.result_payload or {}).get("analysis_summary") or (c.content_text or "")[:90]
            lines.append(f"Cell #{idx} [{c.input_type}/{c.context_type}] -> {sev} (Cost: ${c.cost_usd})")
            lines.append(f"  Detail: {summary[:100]}")
        pdf_bytes = _build_minimal_pdf(lines)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="report_{report.id}.pdf"'},
        )

    # Default: CSV (UTF-8 BOM để mở tiếng Việt chuẩn trên Excel)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "order_index",
            "cell_id",
            "input_type",
            "context_type",
            "strategy_name",
            "status",
            "max_severity",
            "categories",
            "legal_references",
            "analysis_summary",
            "cost_usd",
            "content_preview",
        ]
    )
    for c in report.cells:
        payload = c.result_payload or {}
        violations = payload.get("violations") or []
        cats = "; ".join(v.get("category", "") for v in violations) or "SAFE"
        refs = "; ".join(v.get("legal_reference", "") for v in violations)
        writer.writerow(
            [
                c.order_index,
                str(c.id),
                c.input_type,
                c.context_type,
                c.strategy_name,
                c.status,
                c.max_severity or "",
                cats,
                refs,
                payload.get("analysis_summary", ""),
                str(c.cost_usd),
                (c.content_text or "")[:300],
            ]
        )

    csv_bytes = buf.getvalue().encode("utf-8-sig")
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="report_{report.id}.csv"'},
    )