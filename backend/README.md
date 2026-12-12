# Backend Development Environment

FastAPI backend for the Intelligent Disaster Response and Emergency Coordination System.
Incident Management provides persistent CRUD and district lookup. Agent integrations remain planned.

## Setup

From this directory:

```powershell
py -3.15 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

If PowerShell activation is restricted, use `.\.venv\Scripts\python.exe` directly.

## Run

```powershell
.\.venv\Scripts\python.exe -m app.db.init_db
.\.venv\Scripts\python.exe ..\database\scripts\seed_db.py
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

The health endpoint is available at `http://127.0.0.1:8000/api/health`.

Database paths are anchored to the project root, including relative `DATABASE_PATH`
values in `backend/.env`. The default is `data/database/disaster_response.db` from
both supported working directories. Startup and the standalone initializer use the
same Alembic upgrade chain. Old `backend/data/` databases are retained and never
automatically merged or deleted; preserve a backup and review any records before
consolidating a previously customized installation. To seed a custom database,
pass `--database` with the same configured path.

## Incident API contract

- `POST /api/incidents`: create with disaster type (`Flood`, `Landslide`, `Storm`,
  `Other`), existing positive district ID, location, affected population, and severity.
- `GET /api/incidents`, `GET /api/incidents/{id}`: list/details, with explicit UTC timestamps.
- `PUT /api/incidents/{id}`: update supplied fields only; omitted fields are preserved.
  Description may explicitly be null. Required business fields cannot be null.
- `DELETE /api/incidents/{id}`: delete; related allocations or backup requests yield 409.
- `GET /api/districts`: configured districts.

Counters require nonnegative JSON integers, district IDs require positive JSON
integers, and all are bounded by SQLite's signed 64-bit maximum. Booleans, numeric
strings, fractions and overflows are rejected with 422. Resource IDs outside that
range also return 422. The browser accepts safely representable whole-number edits.
Locations are limited to 255 characters, titles to 200 and descriptions to 10,000.
Generated titles are bounded before saving. Existing legacy text remains readable;
editing an unrelated field does not rewrite it. Duplicate POSTs create separate
records; no idempotency contract is implied. Unexpected/protected body fields are
ignored and calculated fields are server-controlled.

## Test and reports

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing --html=test-reports/pytest.html --self-contained-html
```

Tests use temporary SQLite databases and do not call external services.
