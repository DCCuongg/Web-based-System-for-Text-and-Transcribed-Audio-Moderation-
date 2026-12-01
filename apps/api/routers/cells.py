from typing import Optional
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.core.config import get_settings
from apps.api.core.database import get_db
from apps.api.core.rate_limit import enforce_moderation_rate_limit
from apps.api.core.security import get_current_user
from apps.api.models.domain import EvaluationCell, Report, User
from apps.api.schemas.cell import (
    CellCreateRequest,
    CellEnqueueResponse,
    CellResponse,
    CellRunRequest,
    CellUpdateRequest,
)
from apps.api.services.moderation_service import (
    compute_sha256,
    persist_cell_text_hybrid,
    publish_report_event,
)
from apps.api.services.storage import storage_service
from apps.api.worker import run_cell_moderation_task

router = APIRouter(prefix="/api/v1", tags=["Evaluation Cells"])
settings = get_settings()

ALLOWED_AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".ogg", ".flac", ".webm"}


async def _verify_report_access(report_id: uuid.UUID, current_user: User, db: AsyncSession) -> Report:
    result = await db.execute(select(Report).where(Report.id == report_id))
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy báo cáo.")
    if report.user_id != current_user.id and current_user.role != "ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Không có quyền truy cập báo cáo.")
    return report


async def _get_cell_with_access(cell_id: uuid.UUID, current_user: User, db: AsyncSession) -> EvaluationCell:
    result = await db.execute(select(EvaluationCell).where(EvaluationCell.id == cell_id))
    cell = result.scalar_one_or_none()
    if not cell:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy ô kiểm duyệt.")
    await _verify_report_access(cell.report_id, current_user, db)
    return cell


@router.post("/reports/{report_id}/cells", response_model=CellResponse, status_code=status.HTTP_201_CREATED)
async def create_text_cell(
    report_id: uuid.UUID,
    payload: CellCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    report = await _verify_report_access(report_id, current_user, db)
    if not payload.content_text or not payload.content_text.strip():
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Nội dung văn bản không được rỗng.")

    if payload.order_index is None:
        max_idx_res = await db.execute(
            select(func.coalesce(func.max(EvaluationCell.order_index), -1)).where(
                EvaluationCell.report_id == report.id
            )
        )
        next_index = int(max_idx_res.scalar_one()) + 1
    else:
        next_index = payload.order_index

    cell = EvaluationCell(
        id=uuid.uuid4(),
        report_id=report.id,
        order_index=next_index,
        input_type="TEXT",
        context_type=payload.context_type,
        strategy_name=payload.strategy_name or report.default_strategy,
        status="IDLE",
    )
    persist_cell_text_hybrid(cell, payload.content_text)

    db.add(cell)
    await db.commit()
    await db.refresh(cell)
    return CellResponse.model_validate(cell)


@router.post("/reports/{report_id}/cells/audio", response_model=CellResponse, status_code=status.HTTP_201_CREATED)
async def upload_audio_cell(
    report_id: uuid.UUID,
    file: UploadFile = File(...),
    context_type: str = Form(default="ad_voiceover"),
    strategy_name: Optional[str] = Form(default=None),
    order_index: Optional[int] = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Tải tệp âm thanh (.mp3, .wav, .m4a...) lên MinIO và tạo ô kiểm duyệt AUDIO."""
    report = await _verify_report_access(report_id, current_user, db)
    filename = file.filename or "audio.mp3"
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_AUDIO_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Định dạng audio không hỗ trợ ({ext}). Chấp nhận: {sorted(ALLOWED_AUDIO_EXTENSIONS)}",
        )

    raw_bytes = await file.read()
    max_bytes = settings.MAX_AUDIO_UPLOAD_MB * 1024 * 1024
    if not raw_bytes or len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Kích thước tệp âm thanh phải lớn hơn 0 và không vượt quá {settings.MAX_AUDIO_UPLOAD_MB}MB.",
        )

    if order_index is None:
        max_idx_res = await db.execute(
            select(func.coalesce(func.max(EvaluationCell.order_index), -1)).where(
                EvaluationCell.report_id == report.id
            )
        )
        next_index = int(max_idx_res.scalar_one()) + 1
    else:
        next_index = order_index

    cell_id = uuid.uuid4()
    object_key = f"audio/{report.id}/{cell_id}{ext}"
    uri = storage_service.upload_bytes(
        object_key=object_key,
        data=raw_bytes,
        content_type=file.content_type or "audio/mpeg",
    )

    cell = EvaluationCell(
        id=cell_id,
        report_id=report.id,
        order_index=next_index,
        input_type="AUDIO",
        context_type=context_type,
        content_text=None,
        storage_uri=uri,
        content_hash=compute_sha256(uri),
        strategy_name=strategy_name or report.default_strategy,
        status="IDLE",
    )
    db.add(cell)
    await db.commit()
    await db.refresh(cell)
    return CellResponse.model_validate(cell)


@router.patch("/cells/{cell_id}", response_model=CellResponse)
async def update_cell(
    cell_id: uuid.UUID,
    payload: CellUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    cell = await _get_cell_with_access(cell_id, current_user, db)
    if cell.status == "RUNNING":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ô đang xử lý, không thể chỉnh sửa.")

    if payload.order_index is not None:
        cell.order_index = payload.order_index
    if payload.context_type is not None:
        cell.context_type = payload.context_type
    if payload.strategy_name is not None:
        cell.strategy_name = payload.strategy_name
    if payload.content_text is not None:
        persist_cell_text_hybrid(cell, payload.content_text)
        # Đặt lại trạng thái IDLE vì nội dung đã thay đổi
        cell.status = "IDLE"
        cell.max_severity = None
        cell.result_payload = None
        cell.error_message = None

    await db.commit()
    await db.refresh(cell)
    return CellResponse.model_validate(cell)


@router.get("/cells/{cell_id}/full-content")
async def get_cell_full_content(
    cell_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Truy xuất toàn văn nội dung (tự động đọc từ MinIO nếu văn bản dài >= 5.000 ký tự)."""
    cell = await _get_cell_with_access(cell_id, current_user, db)
    if cell.input_type == "TEXT" and cell.storage_uri:
        full_text = storage_service.download_text(cell.storage_uri)
    else:
        full_text = cell.content_text or ""
    return {
        "cell_id": str(cell.id),
        "input_type": cell.input_type,
        "storage_uri": cell.storage_uri,
        "full_text": full_text,
    }


@router.delete("/cells/{cell_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_cell(
    cell_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    cell = await _get_cell_with_access(cell_id, current_user, db)
    await db.delete(cell)
    await db.commit()


@router.post(
    "/cells/{cell_id}/run",
    response_model=CellEnqueueResponse,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(enforce_moderation_rate_limit)],
)
async def run_single_cell(
    cell_id: uuid.UUID,
    payload: Optional[CellRunRequest] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.budget_limit_usd is not None and current_user.budget_used_usd >= current_user.budget_limit_usd:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Tài khoản đã chạm giới hạn ngân sách kiểm duyệt.",
        )

    cell = await _get_cell_with_access(cell_id, current_user, db)
    if cell.status == "RUNNING":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ô kiểm duyệt này đang được xử lý.")

    req = payload or CellRunRequest()
    cell.status = "RUNNING"
    cell.error_message = None
    if req.strategy_name:
        cell.strategy_name = req.strategy_name
    await db.commit()

    publish_report_event(cell.report_id, "cell_status", {"cell_id": str(cell.id), "status": "RUNNING"})
    task = run_cell_moderation_task.delay(
        cell_id=str(cell.id),
        strategy_override=req.strategy_name,
        model_override=req.model_name,
        force_rerun=req.force_rerun,
        mask_pii_override=req.mask_pii,
    )

    return CellEnqueueResponse(
        cell_id=cell.id,
        report_id=cell.report_id,
        status="RUNNING",
        task_id=task.id,
        message="Đã tiếp nhận yêu cầu kiểm duyệt bất đồng bộ.",
    )