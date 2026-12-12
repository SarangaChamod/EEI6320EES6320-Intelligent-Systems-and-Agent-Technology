"""Create the development SQLite database and all tables."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.config.paths import DEFAULT_DATABASE_PATH, resolve_database_path
from alembic import command
from alembic.config import Config


def initialize_database(database_path: Path = DEFAULT_DATABASE_PATH) -> Path:
    database_path = resolve_database_path(database_path)
    database_path.parent.mkdir(parents=True, exist_ok=True)
    config = Config(str(PROJECT_ROOT / "database" / "alembic.ini"))
    config.set_main_option("script_location", str(PROJECT_ROOT / "database" / "migrations"))
    config.set_main_option("sqlalchemy.url", f"sqlite:///{database_path.as_posix()}".replace("%", "%%"))
    command.upgrade(config, "head")
    return database_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Initialize the disaster response SQLite database")
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE_PATH, help="SQLite file path")
    args = parser.parse_args()
    try:
        path = initialize_database(args.database)
        print(f"Database initialized successfully: {path}")
        return 0
    except Exception as exc:
        print(f"Database initialization failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
