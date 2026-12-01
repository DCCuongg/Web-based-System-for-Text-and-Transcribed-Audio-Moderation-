from typing import Optional
import uuid
from celery import Celery

from apps.api.core.config import get_settings
from apps.api.core.database import SyncSessionLocal
from apps.api.services.moderation_service import execute_cell_moderation_sync

settings = get_settings()

celery_app = Celery(
    "moderation_worker",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Ho_Chi_Minh",
    enable_utc=True,
    task_track_started=True,
    worker_prefetch_multiplier=1,
)


@celery_app.task(name="tasks.run_cell_moderation", bind=True)
def run_cell_moderation_task(
    self,
    cell_id: str,
    strategy_override: Optional[str] = None,
    model_override: Optional[str] = None,
    force_rerun: bool = False,
    mask_pii_override: Optional[bool] = None,
) -> dict:
    db = SyncSessionLocal()
    try:
        cell = execute_cell_moderation_sync(
            db=db,
            cell_id=uuid.UUID(cell_id),
            strategy_override=strategy_override,
            model_override=model_override,
            force_rerun=force_rerun,
            mask_pii_override=mask_pii_override,
        )
        return {
            "cell_id": str(cell.id),
            "status": cell.status,
            "max_severity": cell.max_severity,
            "cost_usd": float(cell.cost_usd),
        }
    finally:
        db.close()