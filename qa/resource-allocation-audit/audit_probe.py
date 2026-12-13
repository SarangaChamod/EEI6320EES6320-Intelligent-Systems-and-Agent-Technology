"""Independent Stage 4 probe using only an isolated temporary database."""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.main import create_app
from database.config.database import create_sqlite_engine
from database.models import District, Incident, Resource


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    canonical = ROOT / "data" / "database" / "disaster_response.db"
    before = sha256(canonical)
    with tempfile.TemporaryDirectory(prefix="resource-allocation-qa-") as folder:
        database_path = Path(folder) / "qa.db"
        settings = Settings(database_path=database_path)
        with TestClient(create_app(settings)) as client:
            engine = create_sqlite_engine(f"sqlite:///{database_path.as_posix()}")
            with Session(engine) as session:
                local = District(name="Probe Local", province="QA")
                source_a = District(name="Probe Alpha", province="QA")
                source_b = District(name="Probe Beta", province="QA")
                session.add_all([local, source_a, source_b])
                session.flush()
                incident = Incident(title="Probe Flood", disaster_type="Flood", district_id=local.id, location="Probe Local", affected_population=700, medical_needs=15, vulnerable_people=25, severity="Critical", risk_score=0, priority_level="Low", status="Open", reported_at=datetime.now(timezone.utc))
                session.add(incident)
                session.flush()
                session.add_all([
                    Resource(name="Local Teams", resource_type="Rescue Teams", district_id=local.id, total_quantity=1, available_quantity=1, status="Available"),
                    Resource(name="Alpha Teams", resource_type="Rescue Teams", district_id=source_a.id, total_quantity=2, available_quantity=2, status="Available"),
                    Resource(name="Beta Teams", resource_type="Rescue Teams", district_id=source_b.id, total_quantity=2, available_quantity=2, status="Available"),
                    Resource(name="Alpha Boats", resource_type="Boats", district_id=source_a.id, total_quantity=1, available_quantity=1, status="Available"),
                ])
                session.commit()
                incident_id = incident.id
            engine.dispose()

            before_resources = client.get("/api/resources").json()
            recommendation = client.get(f"/api/resource-allocation/recommendations/{incident_id}")
            data = recommendation.json()
            requirements = {item["resource_type"]: item for item in data["requirements"]}
            teams = requirements["Rescue Teams"]
            backup = teams["backup_recommendations"][0]
            after_recommendation_resources = client.get("/api/resources").json()
            confirmed = client.post("/api/resource-allocation/confirm", json={"incident_id": incident_id, "allocations": [{"resource_id": backup["resource_id"], "quantity": 1}]})
            over = client.post("/api/resource-allocation/confirm", json={"incident_id": incident_id, "allocations": [{"resource_id": backup["resource_id"], "quantity": 99}]})
            allocation_id = confirmed.json()[0]["id"]
            released = client.post(f"/api/resource-allocation/{allocation_id}/release")
            after_resources = client.get("/api/resources").json()
            checks = {
                "recommendation_route": recommendation.status_code == 200,
                "all_supported_resource_types_present": set(requirements) == {"Rescue Teams", "Ambulances", "Boats", "Medical Units"},
                "local_before_backup": teams["local_recommendations"][0]["district_name"] == "Probe Local",
                "multiple_backup_districts_are_deterministic": [item["source_district"] for item in teams["backup_recommendations"]] == ["Probe Alpha", "Probe Beta"],
                "recommendation_does_not_mutate_inventory": before_resources == after_recommendation_resources,
                "source_and_destination_recorded": confirmed.status_code == 201 and confirmed.json()[0]["source_district"] == "Probe Alpha" and confirmed.json()[0]["destination_district"] == "Probe Local",
                "over_allocation_rejected": over.status_code == 409,
                "release_restores_inventory": released.status_code == 200,
                "quantity_invariants_hold": all(item["available_quantity"] + item["allocated_quantity"] == item["total_quantity"] for item in after_resources),
                "invalid_incident_rejected": client.get("/api/resource-allocation/recommendations/999999").status_code == 404,
                "canonical_database_unchanged": sha256(canonical) == before,
            }
            result = {"before_sha256": before, "after_sha256": sha256(canonical), "checks": checks, "all_checks_ok": all(checks.values()), "recommendation": data, "confirmed": confirmed.json(), "released": released.json()}
            output = ROOT / "qa" / "resource-allocation-audit" / "rerun-2026-12-13"
            output.mkdir(parents=True, exist_ok=True)
            (output / "audit-results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
            print(json.dumps(result, indent=2))
            return 0 if result["all_checks_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
