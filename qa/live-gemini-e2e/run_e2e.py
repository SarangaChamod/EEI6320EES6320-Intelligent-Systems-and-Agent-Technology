from __future__ import annotations

import hashlib
import json
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.main import create_app
from database.models import District, Incident, Resource
from database.scripts.init_db import initialize_database


ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "qa" / "live-gemini-e2e" / "isolated-e2e.sqlite"


def digest_incidents(engine) -> str:
    with Session(engine) as session:
        rows = [
            tuple(row)
            for row in session.execute(
                select(Incident.id, Incident.title, Incident.affected_population, Incident.medical_needs, Incident.vulnerable_people, Incident.risk_score, Incident.priority_level).order_by(Incident.id)
            )
        ]
    return hashlib.sha256(json.dumps(rows, default=str).encode()).hexdigest()


def main() -> None:
    if DB.exists():
        DB.unlink()
    initialize_database(DB)
    engine = create_engine(f"sqlite:///{DB.as_posix()}")
    with Session(engine) as session:
        district = District(name="Gampaha", province="Western")
        backup = District(name="Colombo", province="Western")
        session.add_all([district, backup])
        session.flush()
        session.add_all([
            Resource(name="Local rescue teams", resource_type="Rescue Teams", district_id=district.id, total_quantity=20, available_quantity=20, status="Available"),
            Resource(name="Local ambulances", resource_type="Ambulances", district_id=district.id, total_quantity=20, available_quantity=20, status="Available"),
            Resource(name="Local boats", resource_type="Boats", district_id=district.id, total_quantity=10, available_quantity=10, status="Available"),
            Resource(name="Local medical units", resource_type="Medical Units", district_id=district.id, total_quantity=10, available_quantity=10, status="Available"),
            Resource(name="Backup rescue teams", resource_type="Rescue Teams", district_id=backup.id, total_quantity=10, available_quantity=10, status="Available"),
        ])
        session.commit()

    settings = Settings(database_path=DB)
    app = create_app(settings)
    engine = create_engine(f"sqlite:///{DB.as_posix()}")
    results: dict[str, object] = {"database": str(DB), "gemini_model": settings.gemini_model, "key_configured": bool(settings.gemini_api_key)}
    with TestClient(app) as client:
        report = "Severe flooding in Ragama, Gampaha affected 600 people. Thirty vulnerable elderly residents need evacuation and twenty people need medical assistance. Roads are blocked and urgent rescue support is required."
        monitoring = client.post("/api/monitoring/analyze", json={"report": report})
        results["monitoring_status"] = monitoring.status_code
        results["monitoring"] = monitoring.json()
        extraction = monitoring.json()["extraction"]
        incident_payload = {"disaster_type": extraction["disaster_type"], "district_id": 1, "location": extraction["location"] or "Ragama", "description": report, "affected_population": extraction["affected_population"] or 0, "severity": "High", "medical_needs": extraction["medical_needs"] or 0, "vulnerable_people": extraction["vulnerable_people"] or 0, "status": "Open"}
        created = client.post("/api/incidents", json=incident_payload)
        results["incident_create_status"] = created.status_code
        incident_id = created.json()["id"]
        before = digest_incidents(engine)
        risk = client.get(f"/api/risk-assessment/incidents/{incident_id}")
        results["risk_status"] = risk.status_code
        results["risk"] = risk.json()
        allocation = client.get(f"/api/resource-allocation/recommendations/{incident_id}")
        results["allocation_status"] = allocation.status_code
        results["allocation"] = allocation.json()
        recommendation_only_digest = digest_incidents(engine)
        lines = []
        for requirement in allocation.json().get("requirements", []):
            for option in requirement.get("local_recommendations", []):
                if option["recommended_quantity"] > 0:
                    lines.append({"resource_id": option["resource_id"], "quantity": option["recommended_quantity"]})
                    break
        confirmation = client.post("/api/resource-allocation/confirm", json={"incident_id": incident_id, "allocations": lines[:1]}) if lines else None
        results["confirmation_status"] = confirmation.status_code if confirmation else None
        results["confirmation"] = confirmation.json() if confirmation else None
        release = client.post(f"/api/resource-allocation/{confirmation.json()[0]['id']}/release") if confirmation and confirmation.status_code == 201 else None
        results["release_status"] = release.status_code if release else None
        results["release"] = release.json() if release else None
        results["incident_hash_before"] = before
        results["incident_hash_after_recommendation"] = recommendation_only_digest
        results["recommendation_non_mutating"] = before == recommendation_only_digest
        results["workflow_ok"] = all([monitoring.status_code == 200, created.status_code == 201, risk.status_code == 200, allocation.status_code == 200, results["recommendation_non_mutating"], confirmation is not None and confirmation.status_code == 201, release is not None and release.status_code == 200])
    print(json.dumps(results, indent=2, default=str))


if __name__ == "__main__":
    main()
