from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.main import create_app
from database.config.database import create_sqlite_engine
from database.models import District, Incident, Resource


@pytest.fixture
def allocation_client(tmp_path: Path):
    settings = Settings(database_path=tmp_path / "allocation.db")
    with TestClient(create_app(settings)) as test_client:
        engine = create_sqlite_engine(f"sqlite:///{settings.database_path.as_posix()}")
        with Session(engine) as session:
            local = District(name="Local", province="Test")
            remote = District(name="Remote", province="Test")
            session.add_all([local, remote])
            session.flush()
            incident = Incident(title="Flood test", disaster_type="Flood", district_id=local.id, location="Local", affected_population=600, medical_needs=10, vulnerable_people=20, severity="High", risk_score=0, priority_level="Low", status="Open", reported_at=datetime.now(timezone.utc))
            session.add(incident)
            session.flush()
            session.add_all([
                Resource(name="Local teams", resource_type="Rescue Teams", district_id=local.id, total_quantity=1, available_quantity=1, status="Available"),
                Resource(name="Remote teams", resource_type="Rescue Teams", district_id=remote.id, total_quantity=4, available_quantity=4, status="Available"),
                Resource(name="Local boats", resource_type="Boats", district_id=local.id, total_quantity=0, available_quantity=0, status="Depleted"),
                Resource(name="Remote boats", resource_type="Boats", district_id=remote.id, total_quantity=3, available_quantity=3, status="Available"),
            ])
            session.commit()
            incident_id = incident.id
            local_id = local.id
            remote_id = remote.id
        engine.dispose()
        yield test_client, incident_id, local_id, remote_id


def test_resources_can_be_created_retrieved_and_updated_with_derived_allocated_quantity(allocation_client):
    client, _, local_id, _ = allocation_client
    created = client.post("/api/resources", json={"name": "Local ambulances", "resource_type": "Ambulances", "district_id": local_id, "total_quantity": 5, "available_quantity": 5})
    assert created.status_code == 201, created.text
    assert created.json()["allocated_quantity"] == 0
    updated = client.put(f"/api/resources/{created.json()['id']}", json={"available_quantity": 2})
    assert updated.status_code == 200
    assert updated.json()["allocated_quantity"] == 3
    assert updated.json()["available_quantity"] + updated.json()["allocated_quantity"] == updated.json()["total_quantity"]


def test_invalid_resource_values_are_rejected(allocation_client):
    client, _, local_id, _ = allocation_client
    response = client.post("/api/resources", json={"name": "Invalid", "resource_type": "Boats", "district_id": local_id, "total_quantity": 2, "available_quantity": 3})
    assert response.status_code == 422


def test_recommendation_uses_local_then_regional_backup_without_mutating_inventory(allocation_client):
    client, incident_id, _, _ = allocation_client
    before = client.get("/api/resources").json()
    response = client.get(f"/api/resource-allocation/recommendations/{incident_id}")
    assert response.status_code == 200, response.text
    requirements = {item["resource_type"]: item for item in response.json()["requirements"]}
    teams = requirements["Rescue Teams"]
    assert teams["required_quantity"] == 3
    assert teams["local_recommendations"][0]["recommended_quantity"] == 1
    assert teams["backup_recommendations"][0]["source_district"] == "Remote"
    assert teams["remaining_shortage"] == 0
    boats = requirements["Boats"]
    assert boats["backup_recommendations"][0]["quantity"] == 3
    assert client.get("/api/resources").json() == before


def test_confirmation_is_bounded_and_release_restores_availability(allocation_client):
    client, incident_id, _, _ = allocation_client
    recommendation = client.get(f"/api/resource-allocation/recommendations/{incident_id}").json()
    resource_id = recommendation["requirements"][0]["local_recommendations"][0]["resource_id"]
    confirmed = client.post("/api/resource-allocation/confirm", json={"incident_id": incident_id, "allocations": [{"resource_id": resource_id, "quantity": 1}]})
    assert confirmed.status_code == 201, confirmed.text
    allocation_id = confirmed.json()[0]["id"]
    current = next(item for item in client.get("/api/resources").json() if item["id"] == resource_id)
    assert current["available_quantity"] == 0 and current["allocated_quantity"] == current["total_quantity"]
    over = client.post("/api/resource-allocation/confirm", json={"incident_id": incident_id, "allocations": [{"resource_id": resource_id, "quantity": 1}]})
    assert over.status_code == 409
    released = client.post(f"/api/resource-allocation/{allocation_id}/release")
    assert released.status_code == 200
    restored = next(item for item in client.get("/api/resources").json() if item["id"] == resource_id)
    assert restored["available_quantity"] == 1 and restored["allocated_quantity"] == 0
    assert client.post(f"/api/resource-allocation/{allocation_id}/release").status_code == 409


def test_backup_confirmation_records_source_and_destination(allocation_client):
    client, incident_id, _, _ = allocation_client
    recommendation = client.get(f"/api/resource-allocation/recommendations/{incident_id}").json()
    backup = next(item for requirement in recommendation["requirements"] for item in requirement["backup_recommendations"])
    confirmed = client.post("/api/resource-allocation/confirm", json={"incident_id": incident_id, "allocations": [{"resource_id": backup["resource_id"], "quantity": 1}]})
    assert confirmed.status_code == 201
    result = confirmed.json()[0]
    assert result["source_district"] == "Remote"
    assert result["destination_district"] == "Local"
    assert client.get(f"/api/resource-allocation/allocations/{incident_id}").json()[0]["allocation_status"] == "Allocated"


def test_concurrent_confirmations_cannot_over_allocate(allocation_client):
    client, incident_id, _, _ = allocation_client
    resource_id = client.get("/api/resources").json()[0]["id"]

    def confirm_once():
        return client.post("/api/resource-allocation/confirm", json={"incident_id": incident_id, "allocations": [{"resource_id": resource_id, "quantity": 1}]}).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = list(pool.map(lambda _: confirm_once(), range(2)))
    assert sorted(statuses) == [201, 409]
