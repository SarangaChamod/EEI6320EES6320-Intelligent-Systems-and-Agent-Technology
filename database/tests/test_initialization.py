from pathlib import Path

from sqlalchemy import create_engine, inspect

from database.scripts.init_db import initialize_database
from database.scripts.seed_db import seed_database


def test_initialization_is_repeatable(tmp_path: Path):
    path = tmp_path / "nested" / "database.db"
    initialize_database(path)
    initialize_database(path)
    assert path.exists()
    engine = create_engine(f"sqlite:///{path.as_posix()}")
    assert set(inspect(engine).get_table_names()) == {"districts", "incidents", "resources", "resource_allocations", "backup_resource_requests", "alembic_version"}
    with engine.connect() as connection:
        assert connection.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one() == "0003_incident_counter_guards"
    engine.dispose()


def test_seed_is_idempotent(tmp_path: Path):
    path = tmp_path / "seed.db"
    seed_database(path)
    seed_database(path)
    engine = create_engine(f"sqlite:///{path.as_posix()}")
    with engine.connect() as connection:
        assert connection.exec_driver_sql("SELECT COUNT(*) FROM districts").scalar_one() == 5
        assert connection.exec_driver_sql("SELECT COUNT(*) FROM resources").scalar_one() == 4
