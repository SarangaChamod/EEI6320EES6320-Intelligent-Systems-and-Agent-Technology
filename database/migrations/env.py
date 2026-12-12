from __future__ import annotations

import sys
from pathlib import Path

from alembic import context
from sqlalchemy import engine_from_config, pool
from sqlalchemy.engine import make_url

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from database.models import Base  # noqa: E402
from database.config.paths import resolve_database_path

config = context.config
target_metadata = Base.metadata
url = make_url(config.get_main_option("sqlalchemy.url"))
if url.get_backend_name() == "sqlite" and url.database and url.database != ":memory:":
    config.set_main_option("sqlalchemy.url", url.set(database=resolve_database_path(url.database).as_posix()).render_as_string(hide_password=False).replace("%", "%%"))


def run_migrations_offline() -> None:
    context.configure(url=config.get_main_option("sqlalchemy.url"), target_metadata=target_metadata, literal_binds=True, dialect_opts={"paramstyle": "named"})
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(config.get_section(config.config_ini_section, {}), prefix="sqlalchemy.", poolclass=pool.NullPool)
    with connectable.connect() as connection:
        if connection.dialect.name == "sqlite":
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")
            # PRAGMA autobegins a SQLAlchemy transaction; finish it before Alembic
            # takes ownership, otherwise revisions and DDL can be rolled back.
            connection.commit()
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
    connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
