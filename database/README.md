# Database Foundation

SQLite database foundation for the Intelligent Disaster Response and Emergency Coordination System.

## Location

The development database is created only at `data/database/disaster_response.db`. The directory is created automatically by the scripts. Tests use isolated temporary databases and never touch the development file.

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

The initial revision creates tables from the shared SQLAlchemy metadata. Future revisions should be reviewed before applying.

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
