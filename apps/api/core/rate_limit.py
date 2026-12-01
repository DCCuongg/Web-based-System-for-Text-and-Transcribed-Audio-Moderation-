import time
from collections import defaultdict
from typing import Dict, List

from fastapi import Depends, HTTPException, status
import redis.asyncio as aioredis

from apps.api.core.config import get_settings
from apps.api.core.security import get_current_user
from apps.api.models.domain import User

settings = get_settings()
_memory_buckets: Dict[str, List[float]] = defaultdict(list)


async def enforce_moderation_rate_limit(
    current_user: User = Depends(get_current_user),
) -> None:
    """Giới hạn số lượt kích hoạt kiểm duyệt mỗi phút theo từng user (Redis + In-memory fallback)."""
    limit = settings.RATE_LIMIT_PER_MINUTE
    if limit <= 0 or current_user.role == "ADMIN":
        return

    window_bucket = int(time.time() // 60)
    key = f"ratelimit:moderation:{current_user.id}:{window_bucket}"

    try:
        r = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
        async with r:
            count = await r.incr(key)
            if count == 1:
                await r.expire(key, 65)
            if count > limit:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"Vượt quá giới hạn {limit} lượt kiểm duyệt/phút. Vui lòng thử lại sau ít giây.",
                )
        return
    except HTTPException:
        raise
    except Exception:
        # Fallback an toàn nếu Redis chưa sẵn sàng trong môi trường test cục bộ
        now = time.time()
        timestamps = [ts for ts in _memory_buckets[str(current_user.id)] if now - ts < 60.0]
        if len(timestamps) >= limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Vượt quá giới hạn {limit} lượt kiểm duyệt/phút.",
            )
        timestamps.append(now)
        _memory_buckets[str(current_user.id)] = timestamps