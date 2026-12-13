from functools import lru_cache
from pathlib import Path
import sys

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
from database.config.paths import DEFAULT_DATABASE_PATH, resolve_database_path


class Settings(BaseSettings):
    app_name: str = "Intelligent Disaster Response API"
    app_env: str = "development"
    log_level: str = "INFO"
    database_path: Path = DEFAULT_DATABASE_PATH
    allowed_origins: str = "http://localhost:3000,http://localhost:5173"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-flash-latest"

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / "backend" / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("database_path", mode="before")
    @classmethod
    def canonical_database_path(cls, value: str | Path) -> Path:
        return resolve_database_path(value)

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
