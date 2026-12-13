"""Independent cross-stage acceptance probe on an isolated SQLite database."""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.main import create_app
from app.services.fallback_monitoring import extract_with_fallback
from database.config.database import create_sqlite_engine
from database.models import District, Resource


class _UnavailableGemini:
    def extract(self, report):
        from app.services.gemini import GeminiUnavailable
        raise GeminiUnavailable("controlled QA fallback")


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    canonical = ROOT / "data" / "database" / "disaster_response.db"
    before_hash = file_hash(canonical)
    report = "A severe Flood in Ragama, Gampaha has affected 600 people; 20 people need medical care and 30 vulnerable elderly residents. Roads blocked."
    extraction = extract_with_fallback(report)
    checks: dict[str, bool] = {}
    with tempfile.TemporaryDirectory(prefix="final-system-qa-") as folder:
        database_path = Path(folder) / "qa.db"
        settings = Settings(database_path=database_path)
        with TestClient(create_app(settings)) as client:
            engine = create_sqlite_engine(f"sqlite:///{database_path.as_posix()}")
            with Session(engine) as session:
                gampaha = District(name="Gampaha", province="Western")
                colombo = District(name="Colombo", province="Western")
                session.add_all([gampaha, colombo])
                session.flush()
                session.add_all([
                    Resource(name="Gampaha Teams", resource_type="Rescue Teams", district_id=gampaha.id, total_quantity=1, available_quantity=1, status="Available"),
                    Resource(name="Colombo Teams", resource_type="Rescue Teams", district_id=colombo.id, total_quantity=3, available_quantity=3, status="Available"),
                    Resource(name="Colombo Boats", resource_type="Boats", district_id=colombo.id, total_quantity=2, available_quantity=2, status="Available"),
                    Resource(name="Gampaha Medical", resource_type="Medical Units", district_id=gampaha.id, total_quantity=1, available_quantity=1, status="Available"),
                ])
                session.commit()
                gampaha_id = gampaha.id
                colombo_id = colombo.id
                resource_ids = [item.id for item in session.query(Resource).order_by(Resource.id).all()]
            engine.dispose()

            with patch("app.api.routes.monitoring.analyze_report", lambda text: __import__("app.services.monitoring", fromlist=["analyze_report"]).analyze_report(text, gemini=_UnavailableGemini())):
                monitoring = client.post("/api/monitoring/analyze", json={"report": report})
            monitored = monitoring.json()
            checks["monitoring_api_accepts_report"] = monitoring.status_code == 200
            checks["fallback_source_and_extraction"] = monitored.get("source") == "fallback" and monitored["extraction"]["disaster_type"] == "Flood" and monitored["extraction"]["district"] == "Gampaha" and monitored["extraction"]["affected_population"] == 600 and monitored["extraction"]["medical_needs"] == 20 and monitored["extraction"]["vulnerable_people"] == 30
            checks["missing_monitoring_information_is_explicit"] = "Affected population was not stated." in extract_with_fallback("Flood reported in Gampaha.").assumptions

            incident_payload = {"title": "Flood at Ragama", "disaster_type": monitored["extraction"]["disaster_type"], "district_id": gampaha_id, "location": monitored["extraction"]["location"], "description": report, "affected_population": monitored["extraction"]["affected_population"], "severity": "Critical", "medical_needs": monitored["extraction"]["medical_needs"], "vulnerable_people": monitored["extraction"]["vulnerable_people"], "status": "Open"}
            created = client.post("/api/incidents", json=incident_payload)
            incident_id = created.json()["id"]
            checks["incident_creation_persists"] = created.status_code == 201 and client.get(f"/api/incidents/{incident_id}").status_code == 200
            duplicate_submission = client.post("/api/incidents", json=incident_payload)
            checks["duplicate_incident_submission_prevented"] = duplicate_submission.status_code in {409, 422}
            checks["invalid_incident_input_rejected"] = client.post("/api/incidents", json={"disaster_type": "Flood", "district_id": gampaha_id, "location": "", "affected_population": -1, "severity": "Critical"}).status_code == 422

            risk = client.get(f"/api/risk-assessment/incidents/{incident_id}")
            risk_data = risk.json()
            checks["risk_assessment_uses_same_incident"] = risk.status_code == 200 and risk_data["incident_id"] == incident_id and risk_data["assessment_status"] == "Complete"
            checks["risk_explanations_match_factors"] = all(factor["explanation"] for factor in risk_data["factors"])

            resources_before_recommendation = client.get("/api/resources").json()
            recommendation = client.get(f"/api/resource-allocation/recommendations/{incident_id}")
            recommendation_data = recommendation.json()
            teams = next(item for item in recommendation_data["requirements"] if item["resource_type"] == "Rescue Teams")
            boats = next(item for item in recommendation_data["requirements"] if item["resource_type"] == "Boats")
            checks["allocation_uses_risk_and_incident"] = recommendation.status_code == 200 and recommendation_data["incident_id"] == incident_id and recommendation_data["risk_score"] == risk_data["risk_score"]
            checks["local_before_regional_backup"] = teams["local_recommendations"][0]["district_name"] == "Gampaha" and any(item["source_district"] == "Colombo" for item in teams["backup_recommendations"])
            checks["shortages_are_calculated"] = boats["remaining_shortage"] == 2
            checks["recommendation_does_not_mutate_inventory"] = resources_before_recommendation == client.get("/api/resources").json()

            local_resource = teams["local_recommendations"][0]["resource_id"]
            remote_resource = teams["backup_recommendations"][0]["resource_id"]
            confirmed = client.post("/api/resource-allocation/confirm", json={"incident_id": incident_id, "allocations": [{"resource_id": local_resource, "quantity": 1}, {"resource_id": remote_resource, "quantity": 1}]})
            checks["confirmation_updates_inventory"] = confirmed.status_code == 201 and all(item["available_quantity"] + item["allocated_quantity"] == item["total_quantity"] for item in client.get("/api/resources").json())
            checks["backup_source_destination_correct"] = confirmed.status_code == 201 and confirmed.json()[1]["source_district"] == "Colombo" and confirmed.json()[1]["destination_district"] == "Gampaha"
            duplicate = client.post("/api/resource-allocation/confirm", json={"incident_id": incident_id, "allocations": [{"resource_id": local_resource, "quantity": 1}]})
            checks["over_allocation_rejected"] = duplicate.status_code == 409
            released = client.post(f"/api/resource-allocation/{confirmed.json()[0]['id']}/release")
            checks["release_restores_and_duplicate_release_rejected"] = released.status_code == 200 and client.post(f"/api/resource-allocation/{confirmed.json()[0]['id']}/release").status_code == 409

            changed_resource = client.put(f"/api/resources/{remote_resource}", json={"available_quantity": 0})
            stale_confirmation = client.post("/api/resource-allocation/confirm", json={"incident_id": incident_id, "allocations": [{"resource_id": remote_resource, "quantity": 1}]})
            checks["resource_change_between_recommendation_and_confirmation_rejected"] = changed_resource.status_code == 200 and stale_confirmation.status_code == 409

            updated = client.put(f"/api/incidents/{incident_id}", json={"affected_population": 1000})
            new_risk = client.get(f"/api/risk-assessment/incidents/{incident_id}").json()
            checks["updated_incident_reassessed"] = updated.status_code == 200 and new_risk["risk_score"] != risk_data["risk_score"]

            contradiction = client.post("/api/incidents", json={"title": "Contradictory", "disaster_type": "Flood", "district_id": gampaha_id, "location": "Gampaha", "affected_population": 10, "severity": "High", "medical_needs": 20, "vulnerable_people": 15, "status": "Open"})
            contradiction_risk = client.get(f"/api/risk-assessment/incidents/{contradiction.json()['id']}").json()
            checks["contradictions_marked_needs_information"] = contradiction_risk["assessment_status"] == "Needs information" and len(contradiction_risk["limitations"]) >= 3

            deletion_candidate = client.post("/api/incidents", json={"title": "Recommendation-only", "disaster_type": "Flood", "district_id": gampaha_id, "location": "Gampaha", "affected_population": 100, "severity": "Low", "medical_needs": 0, "vulnerable_people": 0, "status": "Open"})
            deletion_id = deletion_candidate.json()["id"]
            checks["recommendation_only_incident_can_be_deleted"] = client.get(f"/api/resource-allocation/recommendations/{deletion_id}").status_code == 200 and client.delete(f"/api/incidents/{deletion_id}").status_code == 204
            checks["deleted_incident_not_assessable"] = client.get(f"/api/risk-assessment/incidents/{deletion_id}").status_code == 404 and client.get(f"/api/resource-allocation/recommendations/{deletion_id}").status_code == 404

            checks["canonical_database_unchanged"] = file_hash(canonical) == before_hash
    result = {"before_sha256": before_hash, "after_sha256": file_hash(canonical), "checks": checks, "all_checks_ok": all(checks.values()), "duplicate_submission_status": duplicate_submission.status_code, "fallback_extraction": extraction.model_dump()}
    output = ROOT / "qa" / "final-system-audit" / "rerun-2026-12-13"
    output.mkdir(parents=True, exist_ok=True)
    (output / "audit-results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0 if result["all_checks_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
