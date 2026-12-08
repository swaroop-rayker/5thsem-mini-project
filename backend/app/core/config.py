"""Application configuration module using pydantic-settings."""

from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_DEV_SECRET_KEY = "dev_secret_key_change_in_production_e9c381f62b8a"


class Settings(BaseSettings):
    """Strongly typed application configuration settings."""

    PROJECT_NAME: str = "Skin Fungal Infection Detection"
    ENVIRONMENT: str = "development"
    API_V1_PREFIX: str = "/api/v1"

    # Cryptographic keys & JWT parameters
    SECRET_KEY: str = DEFAULT_DEV_SECRET_KEY
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    RESET_TOKEN_EXPIRE_MINUTES: int = 15

    # Reject registrations whose email domain has no DNS / mail exchanger.
    EMAIL_DNS_CHECK: bool = True

    # Transactional email (Brevo). Empty key or sender = no provider: tokens are only logged
    # (and returned to the caller in development), exactly as before.
    BREVO_API_KEY: str = ""
    EMAIL_SENDER: str = ""
    EMAIL_SENDER_NAME: str = "Skin Fungal Detection"
    # Public base URL used in email links (the Funnel URL in production).
    PUBLIC_APP_URL: str = "http://localhost:3000"
    VERIFY_TOKEN_EXPIRE_HOURS: int = 24

    # Live cure-plan summaries from MedlinePlus Connect (falls back to curated text).
    MEDLINEPLUS_ENABLED: bool = True
    MEDLINEPLUS_CACHE_FILE: str = "data/medlineplus_cache.json"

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

    @property
    def is_development(self) -> bool:
        return self.ENVIRONMENT.strip().lower() == "development"

    @property
    def email_enabled(self) -> bool:
        """True when a provider is configured; then new accounts must verify their mailbox."""
        return bool(self.BREVO_API_KEY.strip() and self.EMAIL_SENDER.strip())

    @model_validator(mode="after")
    def _require_real_secret_outside_development(self) -> "Settings":
        """Refuses to start a non-development server with a known or weak JWT key."""
        if not self.is_development and (
            self.SECRET_KEY == DEFAULT_DEV_SECRET_KEY or len(self.SECRET_KEY) < 32
        ):
            raise ValueError(
                "SECRET_KEY must be set to a private random value of at least 32 characters "
                "when ENVIRONMENT is not 'development' (see .env.example)."
            )
        return self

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
