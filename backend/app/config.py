from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    app_name: str = "AI Document & Multimedia Q&A Assistant"
    api_prefix: str = "/api"
    jwt_secret_key: str = Field(default="change-me-in-production", alias="JWT_SECRET_KEY")
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24
    database_url: str = Field(
        default=f"sqlite+aiosqlite:///{(BASE_DIR / 'storage' / 'app.db').as_posix()}",
        alias="DATABASE_URL",
    )
    redis_url: str = Field(default="redis://redis:6379/0", alias="REDIS_URL")
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    openai_chat_model: str = Field(default="gpt-4.1-mini", alias="OPENAI_CHAT_MODEL")
    openai_embedding_model: str = Field(
        default="text-embedding-3-small",
        alias="OPENAI_EMBEDDING_MODEL",
    )
    xai_api_key: str | None = Field(default=None, alias="XAI_API_KEY")
    xai_base_url: str = Field(default="https://api.x.ai/v1", alias="XAI_BASE_URL")
    xai_chat_model: str = Field(default="grok-4.3", alias="XAI_CHAT_MODEL")
    uploads_dir: Path = Field(default=BASE_DIR / "storage" / "uploads", alias="UPLOADS_DIR")
    max_upload_size_mb: int = 100
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ]
    enable_redis_cache: bool = Field(default=False, alias="ENABLE_REDIS_CACHE")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    if settings.openai_api_key:
        settings.openai_api_key = settings.openai_api_key.strip() or None
    if settings.xai_api_key:
        settings.xai_api_key = settings.xai_api_key.strip() or None
    settings.uploads_dir.mkdir(parents=True, exist_ok=True)
    return settings
