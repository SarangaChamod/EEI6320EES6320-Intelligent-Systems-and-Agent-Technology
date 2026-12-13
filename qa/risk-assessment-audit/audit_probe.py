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
from database.config.database import create_sqlite_engine
from database.models import Base, District
from database.scripts.seed_db import seed_database
from sqlalchemy.orm import Session


ROOT = Path(__file__).resolve().parents[2]
CANONICAL = ROOT / "data" / "database" / "disaster_response.db"
OUT = Path(__file__).resolve().parent


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def incident(identifier: int, **changes):
    values = {"id": identifier, "title": f"Audit {identifier}", "location": "QA", "disaster_type": "Flood", "affected_population": 100, "vulnerable_people": 10, "medical_needs": 5, "severity": "Medium"}
    values.update(changes)
    return SimpleNamespace(**values)


def independent_expected(item):
    type_points = {"Flood": 15, "Landslide": 20, "Storm": 15, "Other": 8}
    bands = ((0, 0), (50, 8), (200, 16), (500, 24), (1000, 30))
    vuln = ((0, 0), (1, 5), (10, 10), (50, 15), (200, 20))
    medical = ((0, 0), (1, 5), (5, 10), (20, 15), (50, 20))
    severity = {"Critical": 20, "High": 15, "Medium": 10, "Low": 5}
    contributions = [(type_points.get(item.disaster_type), 20), (next((p for n, p in reversed(bands) if item.affected_population >= n), 0) if isinstance(item.affected_population, int) and item.affected_population >= 0 else None, 30), (next((p for n, p in reversed(vuln) if item.vulnerable_people >= n), 0) if isinstance(item.vulnerable_people, int) and item.vulnerable_people >= 0 else None, 20), (next((p for n, p in reversed(medical) if item.medical_needs >= n), 0) if isinstance(item.medical_needs, int) and item.medical_needs >= 0 else None, 20), (severity.get(item.severity), 20)]
    usable = [(points, maximum) for points, maximum in contributions if points is not None]
    score = round(sum(points for points, _ in usable) / sum(maximum for _, maximum in usable) * 100, 2) if usable else 0.0
    level = "Critical" if score >= 80 else "High" if score >= 60 else "Medium" if score >= 35 else "Low"
    return score, level


def run() -> None:
    scenarios = [
        ("Severe flood / large population", incident(1, affected_population=1000, vulnerable_people=200, medical_needs=50, severity="Critical")),
        ("Landslide / vulnerable people", incident(2, disaster_type="Landslide", affected_population=200, vulnerable_people=50, medical_needs=0, severity="High")),
        ("Urgent medical assistance", incident(3, affected_population=10, vulnerable_people=0, medical_needs=50, severity="High")),
        ("Low impact", incident(4, disaster_type="Other", affected_population=0, vulnerable_people=0, medical_needs=0, severity="Low")),
        ("Multiple high factors", incident(5, disaster_type="Landslide", affected_population=999, vulnerable_people=199, medical_needs=49, severity="Critical")),
        ("Missing population", incident(6, affected_population=None)),
        ("Missing severity", incident(7, severity=None)),
        ("Contradictory vulnerable count", incident(8, affected_population=1, vulnerable_people=1000)),
        ("Extreme population", incident(9, affected_population=10**100)),
        ("Minimal information", incident(10, disaster_type=None, affected_population=None, vulnerable_people=None, medical_needs=None, severity=None)),
    ]
    table = []
    for name, item in scenarios:
        expected_score, expected_level = independent_expected(item)
        actual = assess_incident(item)
        table.append({"scenario": name, "expected_score": expected_score, "actual_score": actual.risk_score, "expected_level": expected_level, "actual_level": actual.risk_level.value, "result": expected_score == actual.risk_score and expected_level == actual.risk_level.value, "status": actual.assessment_status.value, "limitations": actual.limitations})

    adversarial = {}
    for label, value in [("negative_population", -1), ("negative_vulnerable", -1), ("negative_medical", -1), ("decimal_population", 1.5), ("boolean_population", True), ("string_population", "100"), ("empty_type", ""), ("unsupported_type", "Alien")]:
        field = "affected_population" if "population" in label else "vulnerable_people" if "vulnerable" in label else "medical_needs" if "medical" in label else "disaster_type"
        result = assess_incident(incident(100, **{field: value}))
        adversarial[label] = {"score": result.risk_score, "status": result.assessment_status.value, "limitations": result.limitations}

    ranking = prioritize_incidents([incident(3, severity="Low"), incident(1, severity="Critical", affected_population=1000, vulnerable_people=200, medical_needs=50), incident(2, severity="Low")])
    original_hash = digest(CANONICAL)
    temp_dir = Path(tempfile.mkdtemp(prefix="risk-audit-"))
    try:
        temp_db = temp_dir / "audit.db"
        seed_database(temp_db)
        app = create_app(Settings(database_path=temp_db))
        with TestClient(app) as client:
            districts = client.get("/api/districts").json()
            district_id = districts[0]["id"]
            created = client.post("/api/incidents", json={"title": "Audit flood", "disaster_type": "Flood", "district_id": district_id, "location": "Audit location", "affected_population": 10, "severity": "Low", "medical_needs": 0, "vulnerable_people": 0, "status": "Open"}).json()
            first = client.get("/api/risk-assessment/incidents").json()
            before = client.get(f"/api/risk-assessment/incidents/{created['id']}").json()
            updated = client.put(f"/api/incidents/{created['id']}", json={"affected_population": 1000, "severity": "Critical"})
            after = client.get(f"/api/risk-assessment/incidents/{created['id']}").json()
            client.delete(f"/api/incidents/{created['id']}")
            remaining = client.get("/api/risk-assessment/incidents").json()
            api = {"districts": len(districts), "created": created["id"], "initial_score": before["risk_score"], "updated_status": updated.status_code, "updated_score": after["risk_score"], "recalculated": after["risk_score"] != before["risk_score"], "deleted_absent": all(row["incident_id"] != created["id"] for row in remaining), "initial_ranked": [row["incident_id"] for row in first]}
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)
    report = {"canonical_sha256_before": original_hash, "canonical_sha256_after": digest(CANONICAL), "scoring_table": table, "all_scoring_matches": all(row["result"] for row in table), "adversarial": adversarial, "ranking_tie_break": [row.incident_id for row in ranking], "api": api}
    (OUT / "audit-results.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    run()
