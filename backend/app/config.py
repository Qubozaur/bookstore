from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, read from environment variables or a .env file."""

    model_config = SettingsConfigDict(env_file=("../.env", ".env"), extra="ignore")

    app_name: str = "Bookstore API"
    database_url: str = (
        "mysql+pymysql://bookstore:bookstore@localhost:3306/bookstore?charset=utf8mb4"
    )
    redis_url: str = "redis://localhost:6379/0"

    jwt_secret: str = "dev-only-secret-change-me-in-production-0123456789"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 8 * 60
    bcrypt_rounds: int = Field(default=12, ge=4, le=16)

    cors_origins: list[str] = ["http://localhost:5173"]

    catalog_cache_ttl_seconds: int = 300
    login_max_attempts: int = 5
    login_window_seconds: int = 60


@lru_cache
def get_settings() -> Settings:
    return Settings()
