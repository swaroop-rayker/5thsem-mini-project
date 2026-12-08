"""Application configuration module using pydantic-settings."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly typed application configuration settings."""

    PROJECT_NAME: str = "Skin Fungal Infection Detection"
    ENVIRONMENT: str = "development"
    API_V1_PREFIX: str = "/api/v1"

    # Cryptographic keys & JWT parameters
    SECRET_KEY: str = "dev_secret_key_change_in_production_e9c381f62b8a"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    RESET_TOKEN_EXPIRE_MINUTES: int = 15

    # Database configuration
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/skin_fungal.sqlite3"

    # Hardware & Inference configuration
    FORCE_CPU: bool = False
    CONFIDENCE_THRESHOLD: float = 0.45
    MAX_IMAGE_SIZE_BYTES: int = 10 * 1024 * 1024  # 10 Megabytes

    # CORS Configuration
    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ]
    CORS_ORIGIN_REGEX: str | None = r"https://.*\.(vercel\.app|duckdns\.org)"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Provides a cached singleton of application settings."""
    return Settings()
