from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
import os
from typing import Any, Dict, Optional
import uuid

import redis
from sqlalchemy import select
from sqlalchemy.orm import Session

from moderation_core.engine import ModerationEngine
from moderation_core.policies.cyber_laws import POLICY_VERSION
from moderation_core.schemas import ContentPayload
from moderation_core.strategies import get_strategy
from moderation_core.stt import SpeechToTextService

from apps.api.core.config import get_settings
from apps.api.core.pii_masker import mask_pii_for_llm
from apps.api.models.domain import EvaluationCache, EvaluationCell, Report, User
from apps.api.services.storage import storage_service

settings = get_settings()


def compute_sha256(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def build_cache_key(
    content_hash: str,
    context_type: str,
    strategy_name: str,
    model_name: str,
    prompt_version: str,
    policy_version: str,
) -> str:
    composite = f"{content_hash}:{context_type}:{strategy_name}:{model_name}:{prompt_version}:{policy_version}"
    return compute_sha256(composite)


def report_channel_name(report_id: uuid.UUID | str) -> str:
    return f"moderation:report:{report_id}"


def publish_report_event(report_id: uuid.UUID | str, event_type: str, payload: Dict[str, Any]) -> None:
    """Phát sự kiện tiến độ kiểm duyệt từng ô qua Redis Pub/Sub cho SSE."""
    message = json.dumps(
        {
            "event": event_type,
            "report_id": str(report_id),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **payload,
        },
        ensure_ascii=False,
    )
    try:
        r = redis.from_url(settings.REDIS_URL, decode_responses=True)
        r.publish(report_channel_name(report_id), message)
        r.close()
    except Exception:
        pass


def persist_cell_text_hybrid(cell: EvaluationCell, full_text: str) -> None:
    """Lưu nội dung ngắn vào PostgreSQL hoặc đẩy văn bản >= 5.000 ký tự sang MinIO."""
    normalized = full_text.strip()
    cell.content_hash = compute_sha256(normalized)
    if len(normalized) >= settings.HYBRID_TEXT_THRESHOLD:
        object_key = f"texts/{cell.report_id}/{cell.id}.txt"
        cell.storage_uri = storage_service.upload_text(object_key, normalized)
        cell.content_text = normalized[:500] + "\n...[Văn bản dài lưu trên Object Storage]"
    else:
        cell.content_text = normalized
        if cell.input_type == "TEXT":
            cell.storage_uri = None


def execute_cell_moderation_sync(
    db: Session,
    cell_id: uuid.UUID,
    strategy_override: Optional[str] = None,
    model_override: Optional[str] = None,
    force_rerun: bool = False,
    mask_pii_override: Optional[bool] = None,
) -> EvaluationCell:
    """Thực thi kiểm duyệt một ô (được gọi bởi Celery Worker)."""
    cell = db.execute(select(EvaluationCell).where(EvaluationCell.id == cell_id)).scalar_one_or_none()
    if not cell:
        raise ValueError(f"Không tìm thấy ô kiểm duyệt {cell_id}")

    report = db.execute(select(Report).where(Report.id == cell.report_id)).scalar_one()
    user = db.execute(select(User).where(User.id == report.user_id)).scalar_one()

    active_strategy_name = strategy_override or cell.strategy_name or report.default_strategy or "cot"
    active_model = model_override or settings.DEFAULT_MODERATION_MODEL
    use_pii_mask = settings.PII_MASKING_ENABLED if mask_pii_override is None else mask_pii_override

    cell.status = "RUNNING"
    cell.strategy_name = active_strategy_name
    cell.error_message = None
    db.commit()

    publish_report_event(
        cell.report_id,
        "cell_status",
        {"cell_id": str(cell.id), "status": "RUNNING", "strategy_name": active_strategy_name},
    )

    try:
        # 1. Lấy toàn văn nội dung (từ PostgreSQL, MinIO TEXT hoặc Speech-to-Text cho AUDIO)
        if cell.input_type == "AUDIO":
            if cell.content_text and cell.content_text.strip():
                full_text = cell.content_text.strip()
            else:
                if not cell.storage_uri:
                    raise ValueError("Ô AUDIO thiếu đường dẫn tệp trên Object Storage.")
                tmp_audio_path = storage_service.download_to_temp_file(cell.storage_uri)
                try:
                    stt = SpeechToTextService(
                        mode=settings.STT_MODE,
                        model_size=settings.STT_MODEL_SIZE,
                        device=settings.STT_DEVICE,
                        compute_type=settings.STT_COMPUTE_TYPE,
                        cpu_threads=settings.STT_CPU_THREADS,
                        beam_size=settings.STT_BEAM_SIZE,
                        vad_filter=settings.STT_VAD_FILTER,
                    )
                    full_text = stt.transcribe(tmp_audio_path, language="vi")
                finally:
                    if os.path.exists(tmp_audio_path):
                        os.remove(tmp_audio_path)

                if not full_text:
                    raise ValueError("Không trích xuất được lời thoại từ tệp âm thanh.")
                cell.content_text = full_text
                cell.content_hash = compute_sha256(full_text)
                db.commit()
                publish_report_event(
                    cell.report_id,
                    "cell_transcribed",
                    {"cell_id": str(cell.id), "transcript_preview": full_text[:200]},
                )
        else:
            if cell.storage_uri:
                full_text = storage_service.download_text(cell.storage_uri).strip()
            else:
                full_text = (cell.content_text or "").strip()

        if not full_text:
            raise ValueError("Nội dung ô kiểm duyệt trống.")

        content_hash = compute_sha256(full_text)
        cell.content_hash = content_hash

        strategy = get_strategy(active_strategy_name)
        cache_key = build_cache_key(
            content_hash=content_hash,
            context_type=cell.context_type,
            strategy_name=strategy.strategy_name,
            model_name=active_model,
            prompt_version=strategy.prompt_version,
            policy_version=POLICY_VERSION,
        )

        # 2. Kiểm tra Content-Addressable Cache (SHA-256)
        if not force_rerun:
            cached = db.execute(
                select(EvaluationCache).where(EvaluationCache.cache_key == cache_key)
            ).scalar_one_or_none()
            if cached is not None:
                cached.hit_count += 1
                payload_copy = dict(cached.result_payload)
                payload_copy["cache_hit"] = True

                cell.result_payload = payload_copy
                cell.max_severity = payload_copy.get("max_severity", "SAFE")
                cell.cost_usd = Decimal("0")
                cell.status = "DONE"
                db.commit()
                db.refresh(cell)

                publish_report_event(
                    cell.report_id,
                    "cell_completed",
                    {
                        "cell_id": str(cell.id),
                        "status": "DONE",
                        "max_severity": cell.max_severity,
                        "cache_hit": True,
                        "cost_usd": 0.0,
                        "result_payload": payload_copy,
                    },
                )
                return cell

        # 3. Kiểm tra hạn mức ngân sách User trước khi gọi LLM mới
        if user.budget_limit_usd is not None and user.budget_used_usd >= user.budget_limit_usd:
            raise PermissionError(
                f"Tài khoản đã chạm giới hạn ngân sách (${user.budget_limit_usd} USD). Vui lòng liên hệ Admin."
            )

        # 4. PII Masking (nếu bật) & Gọi ModerationEngine kèm Model Fallback
        llm_input_text = full_text
        masked_entities = 0
        if use_pii_mask:
            llm_input_text, masked_entities = mask_pii_for_llm(full_text)

        engine = ModerationEngine(
            strategy=strategy,
            model_name=active_model,
            fallback_model=settings.FALLBACK_MODERATION_MODEL,
        )
        mod_result = engine.evaluate(
            ContentPayload(
                text=llm_input_text,
                context_type=cell.context_type,
                metadata={"cell_id": str(cell.id), "pii_masked_count": masked_entities},
            )
        )
        result_dict = mod_result.model_dump(mode="json")
        result_dict["cache_hit"] = False
        result_dict["pii_masked_count"] = masked_entities

        # 5. Lưu vĩnh viễn vào evaluation_cache & cập nhật evaluation_cells
        existing_cache = db.execute(
            select(EvaluationCache).where(EvaluationCache.cache_key == cache_key)
        ).scalar_one_or_none()
        if existing_cache:
            existing_cache.result_payload = result_dict
            existing_cache.model_used = mod_result.model_used or active_model
            existing_cache.hit_count += 1
        else:
            db.add(
                EvaluationCache(
                    cache_key=cache_key,
                    result_payload=result_dict,
                    model_used=mod_result.model_used or active_model,
                    hit_count=1,
                )
            )

        cost_decimal = Decimal(str(mod_result.token_usage.estimated_cost_usd))
        cell.result_payload = result_dict
        cell.max_severity = mod_result.max_severity.value
        cell.cost_usd = cost_decimal
        # Trigger PostgreSQL accumulate_user_budget_on_cell_done sẽ tự động cộng cost_usd vào users.budget_used_usd
        cell.status = "DONE"
        db.commit()
        db.refresh(cell)

        publish_report_event(
            cell.report_id,
            "cell_completed",
            {
                "cell_id": str(cell.id),
                "status": "DONE",
                "max_severity": cell.max_severity,
                "cache_hit": False,
                "cost_usd": float(cost_decimal),
                "result_payload": result_dict,
            },
        )
        return cell

    except Exception as exc:
        db.rollback()
        failed_cell = db.execute(select(EvaluationCell).where(EvaluationCell.id == cell_id)).scalar_one_or_none()
        if failed_cell:
            failed_cell.status = "ERROR"
            failed_cell.error_message = str(exc)
            db.commit()
            publish_report_event(
                failed_cell.report_id,
                "cell_error",
                {"cell_id": str(failed_cell.id), "status": "ERROR", "error_message": str(exc)},
            )
        raise
