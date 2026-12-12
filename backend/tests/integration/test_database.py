import sqlite3
from pathlib import Path

from app.db.database import get_connection, initialize_database


def test_database_initializes_and_accepts_connections(tmp_path: Path) -> None:
    database_path = tmp_path / "nested" / "app.db"

    initialize_database(database_path)
    with get_connection(database_path) as connection:
        result = connection.execute("SELECT 1").fetchone()

    assert database_path.exists()
    assert result[0] == 1
    assert isinstance(result, sqlite3.Row)
