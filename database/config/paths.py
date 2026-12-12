"""Canonical SQLite location, independent of the caller's working directory."""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATABASE_PATH = PROJECT_ROOT / "data" / "database" / "disaster_response.db"


def resolve_database_path(value: str | Path = DEFAULT_DATABASE_PATH) -> Path:
    path = Path(value).expanduser()
    return (path if path.is_absolute() else PROJECT_ROOT / path).resolve()
