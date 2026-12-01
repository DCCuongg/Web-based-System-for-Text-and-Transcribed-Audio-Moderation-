from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from apps.api.core.config import get_settings
from apps.api.core.database import async_engine
from apps.api.routers import auth, cells, policies, reports
from apps.api.services.storage import storage_service

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Đảm bảo bucket MinIO tồn tại khi khởi động API
    try:
        storage_service.ensure_bucket()
    except Exception:
        pass
    yield
    await async_engine.dispose()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Backend API hệ thống kiểm duyệt nội dung văn bản & âm thanh trực tuyến theo Pháp luật Việt Nam.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(policies.router)
app.include_router(reports.router)
app.include_router(cells.router)


@app.get("/health", tags=["Health"])
async def health_check():
    db_ok = False
    try:
        async with async_engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
            db_ok = True
    except Exception:
        db_ok = False

    return {
        "status": "ok" if db_ok else "degraded",
        "database": "connected" if db_ok else "unreachable",
        "environment": settings.ENVIRONMENT,
        "default_model": settings.DEFAULT_MODERATION_MODEL,
    }