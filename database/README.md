# Database Foundation

SQLite database foundation for the Intelligent Disaster Response and Emergency Coordination System.

## Location

The default development database is `data/database/disaster_response.db` under the project root. Relative paths are anchored to that root, not the current working directory. The directory is created automatically by the scripts. Tests use isolated temporary databases and never touch the development file. A custom location can be supplied with `--database`; use the same path in backend `DATABASE_PATH`.

## Setup

From the project root, create and activate a Python virtual environment, then install the database dependencies:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r database\requirements.txt
```

Initialize the schema:

```powershell
python database\scripts\init_db.py
```

Seed the optional sample districts and resource inventory separately:

```powershell
python database\scripts\seed_db.py
```

Both commands are repeatable. Seeding identifies existing districts by name and resources by name plus district, so it does not duplicate sample data.

## Migrations

Run Alembic from the project root:

```powershell
alembic -c database\alembic.ini upgrade head
alembic -c database\alembic.ini revision --autogenerate -m "describe change"
alembic -c database\alembic.ini downgrade -1
```

The initial revision contains a frozen copy of the original schema. Counter columns
are added by revision 0002, which also adopts unversioned installations that already
have the columns. Revision 0003 installs equivalent counter guards on legacy tables
using SQLite triggers; fresh ORM tables also include CHECK constraints. This avoids
rebuilding a parent table with existing allocation/backup relationships. Startup,
initialization and seeding run this same revision-tracked upgrade chain.

Migration 0003 rejects invalid pre-existing counter values with an actionable error
instead of silently modifying or deleting records. Back up an existing database
before an upgrade. Existing `backend/data/` duplicates are left untouched; they are
not automatically merged with the canonical file. Do not run downgrade commands on
real data without reviewing their column/table removal consequences.

## Tests

Run database tests from the project root:

```powershell
pytest database\tests -q
pytest database\tests --junitxml=database\test-report.xml
```

The second command writes a machine-readable test report to `database/test-report.xml`.

## Structure

- `models/`: reusable SQLAlchemy models and relationships.
- `config/`: SQLite engine and session configuration.
- `scripts/`: initialization and optional seed commands.
- `migrations/`: Alembic environment and revisions.
- `schema/`: SQL reference schema and relationship notes.
- `tests/`: isolated integrity and repeatability tests.
- `docs/database-design.md`: architecture, constraints, and Mermaid ER diagram.
