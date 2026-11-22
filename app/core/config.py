"""Application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings matching .env.example."""

    app_name: str = "TourneyHub"
    environment: str = "local"
    debug: bool = True
    secret_key: str = "replace-this-for-local-development"
    database_url: str = "postgresql+psycopg://tourneyhub:tourneyhub@localhost:5432/tourneyhub"
    access_token_expire_minutes: int = 30

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
