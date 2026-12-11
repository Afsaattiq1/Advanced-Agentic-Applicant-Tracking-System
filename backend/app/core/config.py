from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Advanced Agentic ATS"
    APP_ENV: str = "development"
    API_HOST: str = "127.0.0.1"
    API_PORT: int = 8000
    API_V1_PREFIX: str = "/api/v1"

    DATABASE_URL: str = "sqlite:///./storage/ats_local.db"
    JWT_SECRET: str = "dev-insecure-local-secret-change-in-production-32bytes"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    RESUME_STORAGE_PATH: str = "./storage/resumes"
    EMBEDDING_MODEL_ID: str = "bge-m3"
    EMBEDDING_DIMENSIONS: int = 1024
    RERANKER_MODEL_ID: str = "bge-reranker-v2-m3"
    OCR_ENGINE: str = "tesseract"
    LOG_LEVEL: str = "INFO"

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    MAX_UPLOAD_MB: int = 10
    DEFAULT_RETENTION_DAYS: int = 180
    MAX_STAGE_RETRIES: int = 2
    MAX_WORKFLOW_STEPS: int = 25

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def storage_dir(self) -> Path:
        p = Path(self.RESUME_STORAGE_PATH)
        p.mkdir(parents=True, exist_ok=True)
        return p


@lru_cache
def get_settings() -> Settings:
    return Settings()
