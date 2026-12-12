"""Regression coverage for the independent Incident Management audit findings."""
from datetime import datetime
import sqlite3
import pytest
from sqlalchemy.orm import Session
from database.config.database import create_sqlite_engine
from database.config.paths import DEFAULT_DATABASE_PATH, PROJECT_ROOT
from database.models import District, Incident
from app.core.config import Settings
from app.db.database import get_connection


@pytest.fixture
def payload(client, test_settings):
    engine = create_sqlite_engine(f"sqlite:///{test_settings.database_path.as_posix()}")
    with Session(engine) as session:
        district = District(name="QA District", province="QA Province")
        session.add(district); session.commit(); ident = district.id
    engine.dispose()
    return dict(title="Keep title", disaster_type="Flood", district_id=ident,
                location="QA Location", description="Keep description", affected_population=100,
                medical_needs=4, vulnerable_people=8, severity="High", status="Responding")


def test_canonical_paths_do_not_depend_on_working_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert Settings(_env_file=None).database_path == DEFAULT_DATABASE_PATH
    assert Settings(database_path="data/custom.db", _env_file=None).database_path == PROJECT_ROOT / "data/custom.db"


def test_partial_updates_preserve_optional_fields_and_timestamp_zones(client, payload):
    created = client.post("/api/incidents", json=payload).json()
    updated = client.put(f"/api/incidents/{created['id']}", json={"location": "QA Changed"})
    assert updated.status_code == 200
    saved = updated.json()
    assert saved["location"] == "QA Changed"
    for key in ["title", "description", "medical_needs", "vulnerable_people", "status", "reported_at", "created_at"]:
        assert saved[key] == created[key]
    assert saved["id"] == created["id"]
    assert saved["updated_at"] != created["updated_at"]
    retrieved = client.get(f"/api/incidents/{created['id']}").json()
    for key in ["reported_at", "created_at", "updated_at"]:
        assert retrieved[key].endswith("Z")
        assert datetime.fromisoformat(retrieved[key]) == datetime.fromisoformat(saved[key])
    minimum = {k: payload[k] for k in ["disaster_type", "district_id", "location", "affected_population", "severity"]}
    saved = client.put(f"/api/incidents/{created['id']}", json=minimum).json()
    for key in ["title", "description", "medical_needs", "vulnerable_people", "status"]:
        assert saved[key] == payload[key]


@pytest.mark.parametrize("field", ["district_id", "affected_population", "medical_needs", "vulnerable_people"])
@pytest.mark.parametrize("value", [True, "2", 1.5, 10**30, None])
def test_integer_types_and_bounds_are_checked_before_sqlite(client, payload, field, value):
    assert client.post("/api/incidents", json=payload | {field: value}).status_code == 422


@pytest.mark.parametrize("method", ["GET", "PUT", "DELETE"])
def test_huge_resource_ids_return_validation_error(client, payload, method):
    kwargs = {"json": {"location": "QA"}} if method == "PUT" else {}
    response = client.request(method, "/api/incidents/" + str(10**30), **kwargs)
    assert response.status_code == 422
    assert "traceback" not in response.text.lower()


@pytest.mark.parametrize("kind", ["AlienAttack", "flood", "", "   "])
def test_disaster_types_match_form_vocabulary(client, payload, kind):
    assert client.post("/api/incidents", json=payload | {"disaster_type": kind}).status_code == 422


def test_maximum_location_can_generate_bounded_title(client, payload):
    body = payload | {"location": "L" * 255}; body.pop("title")
    response = client.post("/api/incidents", json=body)
    assert response.status_code == 201
    assert len(response.json()["title"]) <= 200
    assert client.get("/api/incidents").status_code == 200


def test_update_can_clear_description_but_not_required_fields(client, payload):
    ident = client.post("/api/incidents", json=payload).json()["id"]
    assert client.put(f"/api/incidents/{ident}", json={"description": None}).json()["description"] is None
    assert client.put(f"/api/incidents/{ident}", json={"severity": None}).status_code == 422
    assert client.get(f"/api/incidents/{ident}").json()["severity"] == "High"


def test_raw_connection_helper_enforces_foreign_keys(client, payload, test_settings):
    ident = client.post("/api/incidents", json=payload).json()["id"]
    with get_connection(test_settings.database_path) as connection:
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute("UPDATE incidents SET district_id=999999 WHERE id=?", (ident,))
    assert client.get(f"/api/incidents/{ident}").json()["district_id"] == payload["district_id"]


def test_legacy_text_remains_readable_and_unchanged_on_unrelated_update(client, payload, test_settings):
    engine = create_sqlite_engine(f"sqlite:///{test_settings.database_path.as_posix()}")
    with Session(engine) as session:
        record = Incident(**(payload | {"title": "L" * 300, "disaster_type": "Historic report type"}),
                          risk_score=43, priority_level="Medium", reported_at=datetime.fromisoformat("2026-12-12T07:00:00+00:00"))
        session.add(record); session.commit(); ident = record.id
    engine.dispose()
    assert client.get("/api/incidents").status_code == 200
    response = client.put(f"/api/incidents/{ident}", json={"location": "QA changed only"})
    assert response.status_code == 200
    assert response.json()["title"] == "L" * 300
    assert response.json()["disaster_type"] == "Historic report type"
    assert response.json()["medical_needs"] == 4
