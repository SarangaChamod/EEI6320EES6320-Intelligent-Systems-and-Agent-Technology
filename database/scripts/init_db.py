"""Create the development SQLite database and all tables."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.config.database import DEFAULT_DATABASE_PATH, create_sqlite_engine
from database.models import Base


def initialize_database(database_path: Path = DEFAULT_DATABASE_PATH) -> Path:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_sqlite_engine(f"sqlite:///{database_path.as_posix()}")
    Base.metadata.create_all(engine)
    engine.dispose()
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
