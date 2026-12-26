import os
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import ValidationInfo, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_CONFIG_PATH = Path(__file__).resolve()
_PROJECT_ROOT = _CONFIG_PATH.parents[3] if len(_CONFIG_PATH.parents) > 3 else Path.cwd()
ROOT_ENV_FILE = _PROJECT_ROOT / ".env"

_DEFAULT_JWT_SECRET = "change-this-super-secret-jwt-key-in-production-2026"
_PLACEHOLDER_PREFIXES = ("your_", "change-this-")


def _mask_secret(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    if len(value) <= 8:
        return "***"
    return f"{value[:6]}...{value[-4:]}"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_ENV_FILE),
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
    STT_MODE: str = "local"
    STT_DEVICE: str = "cpu"
    STT_COMPUTE_TYPE: str = "int8"
    STT_BEAM_SIZE: int = 1
    STT_VAD_FILTER: bool = True
    STT_CPU_THREADS: int = 2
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
    JWT_SECRET_KEY: str = _DEFAULT_JWT_SECRET
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440
    RATE_LIMIT_PER_MINUTE: int = 30
    PII_MASKING_ENABLED: bool = False
    HYBRID_TEXT_THRESHOLD: int = 5000
    MAX_AUDIO_UPLOAD_MB: int = 50

    @field_validator(
        "OPENAI_API_KEY",
        "GEMINI_API_KEY",
        "OPENAI_BASE_URL",
        "FALLBACK_MODERATION_MODEL",
        mode="before",
    )
    @classmethod
    def empty_str_to_none(cls, value: Any) -> Any:
        if value is None:
            return None
        if isinstance(value, str):
            cleaned = value.strip()
            return cleaned or None
        return value

    @field_validator("OPENAI_BASE_URL", mode="after")
    @classmethod
    def normalize_base_url(cls, value: Optional[str]) -> Optional[str]:
        return value.rstrip("/") if value else None

    @field_validator(
        "DEFAULT_MODERATION_MODEL",
        "STT_MODE",
        "STT_MODEL_SIZE",
        "ENVIRONMENT",
        "DATABASE_URL",
        "REDIS_URL",
        "MINIO_ENDPOINT",
        "MINIO_ACCESS_KEY",
        "MINIO_SECRET_KEY",
        "MINIO_BUCKET_NAME",
        "JWT_SECRET_KEY",
        mode="before",
    )
    @classmethod
    def strip_or_default(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None:
            return cls.model_fields[info.field_name].default
        if isinstance(value, str):
            cleaned = value.strip()
            return cleaned if cleaned else cls.model_fields[info.field_name].default
        return value

    @property
    def sync_database_url(self) -> str:
        if "+asyncpg" in self.DATABASE_URL:
            return self.DATABASE_URL.replace("+asyncpg", "+psycopg2")
        return self.DATABASE_URL

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    def sync_ai_env_to_os(self) -> None:
        """Đẩy biến AI từ Settings sang os.environ cho moderation_core (dùng os.getenv)."""
        for key in ("OPENAI_API_KEY", "GEMINI_API_KEY", "OPENAI_BASE_URL"):
            value = getattr(self, key)
            if value and not (os.getenv(key) or "").strip():
                os.environ[key] = value

    def get_config_warnings(self) -> List[str]:
        warnings: List[str] = []
        in_docker = Path("/.dockerenv").exists()

        if self.OPENAI_BASE_URL:
            if not self.OPENAI_API_KEY:
                warnings.append("Đã set OPENAI_BASE_URL nhưng thiếu OPENAI_API_KEY.")
            if in_docker and any(h in self.OPENAI_BASE_URL.lower() for h in ("localhost", "127.0.0.1")):
                warnings.append(
                    "Đang chạy trong Docker nhưng OPENAI_BASE_URL dùng localhost/127.0.0.1 "
                    "(nên đổi sang http://host.docker.internal:20128/v1)."
                )
        elif not self.OPENAI_API_KEY and not self.GEMINI_API_KEY:
            warnings.append("Chưa cấu hình OPENAI_API_KEY hoặc GEMINI_API_KEY.")

        for key in ("OPENAI_API_KEY", "GEMINI_API_KEY"):
            val = getattr(self, key)
            if val and val.lower().startswith(_PLACEHOLDER_PREFIXES):
                warnings.append(f"{key} vẫn đang là giá trị mẫu từ .env.example.")

        if self.ENVIRONMENT.lower() == "production" and self.JWT_SECRET_KEY == _DEFAULT_JWT_SECRET:
            warnings.append("Đang chạy production nhưng vẫn dùng JWT_SECRET_KEY mặc định.")

        return warnings

    def safe_ai_summary(self) -> Dict[str, Any]:
        return {
            "env_file_path": str(ROOT_ENV_FILE),
            "env_file_exists": ROOT_ENV_FILE.exists(),
            "in_docker": Path("/.dockerenv").exists(),
            "openai_base_url": self.OPENAI_BASE_URL,
            "openai_api_key": _mask_secret(self.OPENAI_API_KEY),
            "gemini_api_key": _mask_secret(self.GEMINI_API_KEY),
            "default_model": self.DEFAULT_MODERATION_MODEL,
            "fallback_model": self.FALLBACK_MODERATION_MODEL,
            "stt_mode": self.STT_MODE,
            "stt_model_size": self.STT_MODEL_SIZE,
            "stt_device": self.STT_DEVICE,
            "stt_compute_type": self.STT_COMPUTE_TYPE,
            "warnings": self.get_config_warnings(),
        }


@lru_cache()
def get_settings() -> Settings:
    settings = Settings()
    settings.sync_ai_env_to_os()
    return settings
