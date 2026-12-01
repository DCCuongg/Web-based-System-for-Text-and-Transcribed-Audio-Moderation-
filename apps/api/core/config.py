from functools import lru_cache
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "AI Content Moderation System API"
    APP_VERSION: str = "2.0.0"
    ENVIRONMENT: str = "development"
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173"

    # AI Providers
    OPENAI_API_KEY: Optional[str] = None
    GEMINI_API_KEY: Optional[str] = None
    OPENAI_BASE_URL: Optional[str] = None
    DEFAULT_MODERATION_MODEL: str = "gpt-4o-mini"
    FALLBACK_MODERATION_MODEL: Optional[str] = "gemini-2.5-flash"
    STT_MODE: str = "api"
    STT_MODEL_SIZE: str = "base"

    # PostgreSQL (Async cho FastAPI & Sync cho Celery Worker)
    DATABASE_URL: str = "postgresql+asyncpg://mod_user:mod_password@localhost:5432/moderation_db"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # MinIO / S3
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET_NAME: str = "moderation-assets"
    MINIO_SECURE: bool = False

    # Security & Operational Safeguards
    JWT_SECRET_KEY: str = "change-this-super-secret-jwt-key-in-production-2026"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440
    RATE_LIMIT_PER_MINUTE: int = 30
    PII_MASKING_ENABLED: bool = False
    HYBRID_TEXT_THRESHOLD: int = 5000
    MAX_AUDIO_UPLOAD_MB: int = 50

    @property
    def sync_database_url(self) -> str:
        if "+asyncpg" in self.DATABASE_URL:
            return self.DATABASE_URL.replace("+asyncpg", "+psycopg2")
        return self.DATABASE_URL

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache()
def get_settings() -> Settings:
    return Settings()