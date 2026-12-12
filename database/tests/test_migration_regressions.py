import sqlite3
from pathlib import Path
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.exc import IntegrityError
from database.config.paths import PROJECT_ROOT
from database.config.database import create_sqlite_engine
from database.scripts.init_db import initialize_database
from database.scripts.seed_db import seed_database


def config(path):
    cfg = Config(str(PROJECT_ROOT / "database/alembic.ini"))
    cfg.set_main_option("script_location", str(PROJECT_ROOT / "database/migrations"))
    cfg.set_main_option("sqlalchemy.url", "sqlite:///" + path.as_posix())
    return cfg


def test_fresh_and_legacy_upgrade_retain_revision_and_rows(tmp_path):
    for legacy in [False, True]:
        path = tmp_path / ("legacy.db" if legacy else "fresh.db")
        cfg = config(path)
        if legacy:
            command.upgrade(cfg, "0001_initial_schema")
            with sqlite3.connect(path) as connection:
                connection.execute("INSERT INTO districts (id,name,province) VALUES (1,'QA','QA')")
                connection.execute("INSERT INTO incidents (id,title,disaster_type,district_id,location,affected_population,severity,risk_score,priority_level,status,reported_at) VALUES (7,'Preserve me','Flood',1,'QA',10,'High',43,'Medium','Open',CURRENT_TIMESTAMP)")
        command.upgrade(cfg, "head")
        command.upgrade(cfg, "head")
        with sqlite3.connect(path) as connection:
            assert connection.execute("SELECT version_num FROM alembic_version").fetchone()[0] == "0003_incident_counter_guards"
            assert {"medical_needs", "vulnerable_people"} <= {r[1] for r in connection.execute("PRAGMA table_info(incidents)")}
            if legacy:
                assert connection.execute("SELECT id,title,medical_needs,vulnerable_people FROM incidents").fetchall() == [(7, "Preserve me", 0, 0)]


def test_adopt_unversioned_database_with_relationships_without_rebuilding(tmp_path):
    path = tmp_path / "existing.db"
    seed_database(path)
    with sqlite3.connect(path) as c:
        c.execute("INSERT INTO incidents (id,title,disaster_type,district_id,location,affected_population,medical_needs,vulnerable_people,severity,risk_score,priority_level,status,reported_at) VALUES (7,'Keep','Flood',1,'QA',100,4,8,'High',45,'Medium','Responding',CURRENT_TIMESTAMP)")
        c.execute("INSERT INTO resource_allocations (incident_id,resource_id,quantity,allocation_status,allocated_at) VALUES (7,1,1,'Allocated',CURRENT_TIMESTAMP)")
        c.execute("DELETE FROM alembic_version")
        original = {t:c.execute('SELECT * FROM '+t).fetchall() for t in ['incidents','resource_allocations','districts','resources']}
    initialize_database(path); initialize_database(path)
    with sqlite3.connect(path) as c:
        for table, rows in original.items(): assert c.execute('SELECT * FROM '+table).fetchall() == rows
        assert not c.execute('PRAGMA foreign_key_check').fetchall()


@pytest.mark.parametrize("field", ["medical_needs", "vulnerable_people"])
def test_negative_counters_rejected_by_migrated_database(tmp_path, field):
    path = tmp_path / "checks.db"; seed_database(path)
    with sqlite3.connect(path) as c:
        c.execute("INSERT INTO incidents (id,title,disaster_type,district_id,location,affected_population,medical_needs,vulnerable_people,severity,risk_score,priority_level,status,reported_at) VALUES (1,'Keep','Flood',1,'QA',100,4,8,'High',45,'Medium','Open',CURRENT_TIMESTAMP)")
    engine = create_sqlite_engine("sqlite:///" + path.as_posix())
    with engine.begin() as c:
        with pytest.raises(IntegrityError):c.exec_driver_sql(f"UPDATE incidents SET {field}=-5 WHERE id=1")
    engine.dispose()


def test_invalid_legacy_values_are_not_silently_rewritten(tmp_path):
    path = tmp_path / "invalid-legacy.db"
    command.upgrade(config(path), "0001_initial_schema")
    with sqlite3.connect(path) as c:
        c.execute("ALTER TABLE incidents ADD COLUMN medical_needs INTEGER NOT NULL DEFAULT 0")
        c.execute("ALTER TABLE incidents ADD COLUMN vulnerable_people INTEGER NOT NULL DEFAULT 0")
        c.execute("INSERT INTO districts (id,name,province) VALUES (1,'QA','QA')")
        c.execute("INSERT INTO incidents (id,title,disaster_type,district_id,location,affected_population,medical_needs,vulnerable_people,severity,risk_score,priority_level,status,reported_at) VALUES (7,'Preserve bad value','Flood',1,'QA',10,-5,8,'High',43,'Medium','Open',CURRENT_TIMESTAMP)")
        original = c.execute("SELECT * FROM incidents").fetchall()
    with pytest.raises(RuntimeError, match="no records were changed"):
        initialize_database(path)
    with sqlite3.connect(path) as c:assert c.execute("SELECT * FROM incidents").fetchall() == original
