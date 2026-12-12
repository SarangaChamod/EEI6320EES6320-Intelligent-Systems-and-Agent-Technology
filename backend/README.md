# Backend Development Environment

FastAPI backend foundation for the Intelligent Disaster Response and Emergency Coordination System.
Application features and agent logic are intentionally not implemented yet.

## Setup

From this directory:

```powershell
py -3.15 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

If PowerShell activation is restricted, use `\.venv\Scripts\python.exe` directly.

## Run

```powershell
\.venv\Scripts\python.exe -m app.db.init_db
\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

The health endpoint is available at `http://127.0.0.1:8000/api/health`.

## Test and reports

```powershell
\.venv\Scripts\python.exe -m pytest
\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing --html=test-reports/pytest.html --self-contained-html
```

Tests use temporary SQLite databases and do not call external services.
