from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.services.risk_assessment import assess_incident, prioritize_incidents
from database.scripts.seed_db import seed_database


ROOT = Path(__file__).resolve().parents[2]
CANONICAL = ROOT / "data" / "database" / "disaster_response.db"
OUT = Path(__file__).resolve().parent / "rerun-2026-12-13"


def make(identifier: int, **changes):
    values = {"id": identifier, "title": f"Re-audit {identifier}", "location": "QA", "disaster_type": "Flood", "affected_population": 100, "vulnerable_people": 10, "medical_needs": 5, "severity": "Medium"}
    values.update(changes)
    return SimpleNamespace(**values)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run() -> None:
    complete = make(2, disaster_type="Other", affected_population=0, vulnerable_people=0, medical_needs=0, severity="Low")
    incomplete = make(1, disaster_type="Landslide", affected_population=None, vulnerable_people=None, medical_needs=None, severity="Critical")
    ranked = prioritize_incidents([incomplete, complete])
    incomplete_group = prioritize_incidents([make(5, affected_population=None), make(3, affected_population=None), make(4, severity=None)])

    contradiction = make(7, affected_population=10, vulnerable_people=11, medical_needs=12)
    contradiction_result = assess_incident(contradiction)
    missing_population = assess_incident(make(8, affected_population=None, vulnerable_people=11, medical_needs=12))
    equal_values = assess_incident(make(9, affected_population=10, vulnerable_people=10, medical_needs=10))
    valid = assess_incident(make(10, disaster_type="Flood", affected_population=1000, vulnerable_people=200, medical_needs=50, severity="Critical"))
    valid_explanation = all(abs(factor.points) <= factor.max_points and (not factor.available or str(factor.points).rstrip("0").rstrip(".") in factor.explanation or factor.points == 0) for factor in valid.factors)

    before_hash = sha256(CANONICAL)
    temp_dir = Path(tempfile.mkdtemp(prefix="risk-reaudit-"))
    try:
        temp_db = temp_dir / "isolated.db"
        seed_database(temp_db)
        with TestClient(create_app(Settings(database_path=temp_db))) as client:
            district_id = client.get("/api/districts").json()[0]["id"]
            created = client.post("/api/incidents", json={"title": "Reaudit flood", "disaster_type": "Flood", "district_id": district_id, "location": "QA", "affected_population": 10, "severity": "Low", "medical_needs": 0, "vulnerable_people": 0, "status": "Open"}).json()
            initial = client.get(f"/api/risk-assessment/incidents/{created['id']}").json()
            updated_status = client.put(f"/api/incidents/{created['id']}", json={"affected_population": 1000, "severity": "Critical"}).status_code
            updated = client.get(f"/api/risk-assessment/incidents/{created['id']}").json()
            deleted_status = client.delete(f"/api/incidents/{created['id']}").status_code
            after_delete = client.get("/api/risk-assessment/incidents").json()
            api_checks = {"initial_score": initial["risk_score"], "updated_status": updated_status, "updated_score": updated["risk_score"], "recalculated": updated["risk_score"] != initial["risk_score"], "deleted_status": deleted_status, "deleted_absent": all(row["incident_id"] != created["id"] for row in after_delete)}
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)
    after_hash = sha256(CANONICAL)
    checks = {
        "RA001_complete_before_incomplete": ranked[0].incident_id == 2 and ranked[0].assessment_status.value == "Complete" and ranked[1].incident_id == 1 and ranked[1].assessment_status.value == "Needs information",
        "RA001_provisional_score_preserved": ranked[1].risk_score == 100,
        "RA001_incomplete_id_order": [item.incident_id for item in incomplete_group] == [3, 4, 5],
        "RA002_both_contradictions_flagged": contradiction_result.assessment_status.value == "Needs information" and len([item for item in contradiction_result.limitations if "cannot exceed" in item]) == 2,
        "RA002_missing_population_not_contradiction": not any("cannot exceed" in item for item in missing_population.limitations),
        "RA002_equal_values_complete": equal_values.assessment_status.value == "Complete",
        "valid_score_unchanged": valid.risk_score == 95.45 and valid.risk_level.value == "Critical",
        "explanations_match_factors": valid_explanation,
        "canonical_database_unchanged": before_hash == after_hash,
        **{f"api_{key}": value for key, value in api_checks.items()},
    }
    result = {"before_sha256": before_hash, "after_sha256": after_hash, "checks": checks, "all_checks_ok": all(checks.values()), "contradiction_values_preserved": {"affected_population": contradiction.affected_population, "vulnerable_people": contradiction.vulnerable_people, "medical_needs": contradiction.medical_needs}, "incomplete_ranking": [item.model_dump() for item in ranked], "contradiction_assessment": contradiction_result.model_dump(), "valid_assessment": valid.model_dump()}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "re-audit-results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    if not result["all_checks_ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    run()
