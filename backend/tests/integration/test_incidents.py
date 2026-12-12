from datetime import datetime, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from database.models import District


def district_id(test_settings):
    engine = create_engine(f"sqlite:///{test_settings.database_path}")
    with Session(engine) as session:
        district = District(name="Gampaha", province="Western")
        session.add(district)
        session.commit()
        return district.id


def incident_payload(district: int) -> dict:
    return {
        "disaster_type": "Flood",
        "district_id": district,
        "location": "Ragama",
        "description": "Roads are flooded.",
        "affected_population": 350,
        "severity": "High",
        "medical_needs": 4,
        "vulnerable_people": 12,
    }


def test_incident_crud_and_persistence(client, test_settings):
    district = district_id(test_settings)
    created = client.post("/api/incidents", json=incident_payload(district))
    assert created.status_code == 201
    incident = created.json()
    assert incident["district_id"] == district
    assert incident["risk_score"] > 0

    assert client.get("/api/incidents").json()[0]["id"] == incident["id"]
    assert client.get(f"/api/incidents/{incident['id']}").status_code == 200

    changed = incident_payload(district) | {"location": "Kelaniya", "status": "Responding", "affected_population": 500}
    updated = client.put(f"/api/incidents/{incident['id']}", json=changed)
    assert updated.status_code == 200
    assert updated.json()["location"] == "Kelaniya"

    assert client.delete(f"/api/incidents/{incident['id']}").status_code == 204
    assert client.get(f"/api/incidents/{incident['id']}").status_code == 404

    with open(test_settings.database_path, "rb") as database_file:
        assert database_file.read(16) == b"SQLite format 3\x00"


def test_incident_validation_and_district_foreign_key(client):
    invalid = client.post("/api/incidents", json={"disaster_type": "", "affected_population": -1})
    assert invalid.status_code == 422

    missing_district = client.post("/api/incidents", json=incident_payload(99999))
    assert missing_district.status_code == 422


def test_missing_incident_returns_not_found(client):
    assert client.get("/api/incidents/99999").status_code == 404
    assert client.put("/api/incidents/99999", json=incident_payload(99999)).status_code == 404
    assert client.delete("/api/incidents/99999").status_code == 404
