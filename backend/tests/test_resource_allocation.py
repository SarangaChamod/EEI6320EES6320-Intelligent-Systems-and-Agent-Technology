from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.main import create_app
from app.services.risk_assessment import assess_incident
from database.config.database import create_sqlite_engine
from database.models import District, Incident, Resource


@pytest.fixture
def allocation_client(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setattr("app.services.gemini_risk.get_settings", lambda: Settings(_env_file=None))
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


def test_one_boat_follows_agent_two_ranking_when_incidents_swap_priority(allocation_client):
    client, first, district, _ = allocation_client
    incident_fields = dict(affected_population=200, medical_needs=5, severity="Critical")
    response = client.put(f"/api/incidents/{first}", json={**incident_fields, "title": "Location A", "vulnerable_people": 10})
    assert response.status_code == 200, response.text
    response = client.post("/api/incidents", json={
        **incident_fields, "district_id": district, "disaster_type": "Flood", "location": "Location B",
        "title": "Location B", "vulnerable_people": 0,
    })
    assert response.status_code == 201, response.text
    second = response.json()["id"]
    boat = next(row for row in client.get("/api/resources").json() if row["name"] == "Remote boats")
    boat_id = boat["id"]
    assert client.put(f"/api/resources/{boat_id}", json={"total_quantity": 1, "available_quantity": 1}).status_code == 200
    inventory = client.get("/api/resources").json()

    def plan(incident_id):
        result = client.get(f"/api/resource-allocation/recommendations/{incident_id}")
        assert result.status_code == 200, result.text
        data = result.json()
        return data, next(row for row in data["requirements"] if row["resource_type"] == "Boats")

    def confirm(incident_id):
        return client.post("/api/resource-allocation/confirm", json={
            "incident_id": incident_id, "allocations": [{"resource_id": boat_id, "quantity": 1}],
        })

    for winner, loser, winner_title in [(first, second, "Location A"), (second, first, "Location B")]:
        if winner == second:
            assert client.put(f"/api/incidents/{first}", json={"vulnerable_people": 0}).status_code == 200
            assert client.put(f"/api/incidents/{second}", json={"vulnerable_people": 10}).status_code == 200
        ranks = client.get("/api/risk-assessment/incidents").json()
        assert [row["incident_id"] for row in ranks] == [winner, loser]
        winner_plan, winner_boats = plan(winner)
        loser_plan, loser_boats = plan(loser)
        assert (winner_plan["priority_rank"], loser_plan["priority_rank"]) == (1, 2)
        assert (winner_plan["risk_score"], loser_plan["risk_score"]) == (64.55, 55.45)
        assert winner_boats["required_quantity"] == loser_boats["required_quantity"] == 2
        assert [(row["resource_id"], row["quantity"]) for row in winner_boats["backup_recommendations"]] == [(boat_id, 1)]
        assert loser_boats["backup_recommendations"] == []
        assert loser_boats["higher_priority_incidents"] == [f"#1 {winner_title} (1)"]
        assert (winner_boats["remaining_shortage"], loser_boats["remaining_shortage"]) == (1, 2)
        assert client.get("/api/resources").json() == inventory
        assert confirm(loser).status_code == 409
        assert client.get("/api/resources").json() == inventory

    confirmed = confirm(second)
    assert confirmed.status_code == 201, confirmed.text
    boats = plan(second)[1]
    assert boats["already_allocated_quantity"] == 1
    assert boats["remaining_shortage"] == 1
    assert client.post(f"/api/resource-allocation/{confirmed.json()[0]['id']}/release").status_code == 200
    assert client.get("/api/resources").json() == inventory


def test_allocation_uses_agent_two_provider_ranking_and_excludes_incomplete_cases(allocation_client, monkeypatch):
    client, first, district, _ = allocation_client
    response = client.post("/api/incidents", json={
        "district_id": district, "disaster_type": "Flood", "location": "Small flood",
        "affected_population": 20, "severity": "Low",
    })
    assert response.status_code == 201, response.text
    second = response.json()["id"]
    boat = next(row for row in client.get("/api/resources").json() if row["name"] == "Remote boats")
    assert client.put(f"/api/resources/{boat['id']}", json={"total_quantity": 1, "available_quantity": 1}).status_code == 200

    require_review = False

    def provider_assess(_service, incident):
        assessment = assess_incident(incident)
        score = 99 if incident.id == second else 70
        missing = ["Evacuation route unverified"] if require_review and incident.id == second else []
        return type(assessment).model_validate({
            **assessment.model_dump(), "priority_score": score, "risk_level": "Critical" if score == 99 else "High",
            "missing_information": missing,
        })

    monkeypatch.setattr("app.services.gemini_risk.GeminiRiskAssessmentService.assess", provider_assess)
    ranks = client.get("/api/risk-assessment/incidents").json()
    assert [row["incident_id"] for row in ranks] == [second, first]
    second_plan = client.get(f"/api/resource-allocation/recommendations/{second}").json()
    assert second_plan["priority_rank"] == 1
    boats = next(row for row in second_plan["requirements"] if row["resource_type"] == "Boats")
    assert boats["backup_recommendations"][0]["quantity"] == 1

    require_review = True
    ranks = client.get("/api/risk-assessment/incidents").json()
    assert [(row["incident_id"], row["risk_score"]) for row in ranks] == [(first, 70), (second, 99)]
    first_plan = client.get(f"/api/resource-allocation/recommendations/{first}").json()
    assert first_plan["assessment_source"] == "gemini"
    assert first_plan["risk_score"] == 70
    boats = next(row for row in first_plan["requirements"] if row["resource_type"] == "Boats")
    assert boats["backup_recommendations"][0]["quantity"] == 1
    second_plan = client.get(f"/api/resource-allocation/recommendations/{second}").json()
    assert second_plan["assessment_status"] == "Needs information"
    assert second_plan["priority_rank"] is None
    assert second_plan["requirements"] == []
