"""Application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_INSECURE_SECRET_KEY = "replace-this-for-local-development"


def normalize_database_url(database_url: str) -> str:
    """Ensure Render/platform postgres URLs use SQLAlchemy's psycopg3 dialect."""
    if database_url.startswith("postgres://"):
        return "postgresql+psycopg://" + database_url[len("postgres://") :]
    if database_url.startswith("postgresql://"):
        return "postgresql+psycopg://" + database_url[len("postgresql://") :]
    return database_url


class Settings(BaseSettings):
    """Typed application settings loaded from environment variables."""

    app_name: str = "TourneyHub"
    environment: str = "local"
    release_channel: str = "stable"
    debug: bool = True
    secret_key: str = DEFAULT_INSECURE_SECRET_KEY
    database_url: str = "postgresql+psycopg://tourneyhub:tourneyhub@localhost:5432/tourneyhub"
    access_token_expire_minutes: int = 30
    cors_origins: str = (
        "http://localhost:3000,http://127.0.0.1:3000,"
        "http://localhost:5173,http://127.0.0.1:5173"
    )
    feature_what_if_simulation: bool = True
    feature_form_strength_simulation: bool = True
    feature_csv_export: bool = True
    feature_double_elimination: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    def get_database_url(self) -> str:
        """Return normalized SQLAlchemy database URL."""
        return normalize_database_url(self.database_url)

    def get_cors_origins(self) -> list[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    def get_feature_flags(self) -> dict[str, bool]:
        """Return runtime feature toggles as an API-friendly dictionary."""
        return {
            "what_if_simulation": self.feature_what_if_simulation,
            "form_strength_simulation": self.feature_form_strength_simulation,
            "csv_export": self.feature_csv_export,
            "double_elimination": self.feature_double_elimination,
        }

    def validate_production_security(self) -> None:
        """Refuse to boot in production with the placeholder or weak JWT secret."""
        if self.environment.strip().lower() == "production" and (
            self.secret_key == DEFAULT_INSECURE_SECRET_KEY or len(self.secret_key) < 32
        ):
            raise RuntimeError(
                "Insecure SECRET_KEY is not allowed in production environment"
            )


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
