"""
Central configuration — reads from environment variables / .env file.
All settings are type-validated by Pydantic.
"""

from functools import lru_cache
from typing import List
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True)

    # ── App ────────────────────────────────────────────────────────
    APP_ENV: str = "development"
    SECRET_KEY: str = "change-me-in-production-use-openssl-rand-hex-32"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    DEBUG: bool = APP_ENV == "development"

    # ── Database ───────────────────────────────────────────────────
    DATABASE_URL: str = "sqlite+aiosqlite:///./test.db"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432

    # ── Database extra ─────────────────────────────────
    POSTGRES_USER: str = "nexus_user"
    POSTGRES_PASSWORD: str = "nexus_password"
    POSTGRES_DB: str = "nexus_db"

# ── Redis extra ───────────────────────────────────
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379

    # ── Redis ──────────────────────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"

    # ── AI Models ──────────────────────────────────────────────────
    # ── AI Models ──────────────────────────────────────────────────
    MODEL_DEVICE: str = "cpu"

    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent.parent

    FACE_MODEL_PATH: str = "/models/facenet_model.pt"
    EMOTION_MODEL_PATH: str = "/models/emotion_cnn.pt"
    BERT_MODEL_NAME: str = "bert-base-uncased"

    SKILL_MODEL_PATH: str = str(BASE_DIR / "models/skill_classifier.pkl")
    JOB_MATCH_MODEL_PATH: str = str(BASE_DIR / "models/job_match_vectorizer.pkl")

    FACE_RECOGNITION_THRESHOLD: float = 0.7
    LIVENESS_THRESHOLD: float = 0.85

    # ── Storage ────────────────────────────────────────────────────
    UPLOAD_DIR: str = str(BASE_DIR / "uploads")
    MAX_UPLOAD_SIZE_MB: int = 10

    # ── CORS ───────────────────────────────────────────────────────
    CORS_ORIGINS: List[str] = ["*"]

    # ── WebSocket ──────────────────────────────────────────────────
    WS_HEARTBEAT_INTERVAL: int = 30

    # ── Celery ─────────────────────────────────────────────────────
    CELERY_BROKER_URL: str = REDIS_URL
    CELERY_RESULT_BACKEND: str = REDIS_URL


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton — avoids re-parsing .env on every call."""
    return Settings()


settings = get_settings()
