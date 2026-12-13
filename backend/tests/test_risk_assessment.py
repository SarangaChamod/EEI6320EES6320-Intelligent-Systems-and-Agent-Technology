from types import SimpleNamespace

from app.schemas.risk_assessment import AssessmentStatus, RiskLevel
from app.services.risk_assessment import assess_incident, prioritize_incidents


def incident(identifier=1, **changes):
    values = {"id": identifier, "title": f"Incident {identifier}", "location": "Test", "disaster_type": "Flood", "affected_population": 100, "vulnerable_people": 10, "medical_needs": 5, "severity": "Medium"}
    values.update(changes)
    return SimpleNamespace(**values)


def test_risk_score_is_deterministic_and_explained():
    first = assess_incident(incident())
    second = assess_incident(incident())
    assert first == second
    assert 0 <= first.risk_score <= 100
    assert {factor.name for factor in first.factors} == {"Disaster type", "Affected population", "Vulnerable people", "Medical needs", "Severity"}


def test_all_risk_levels_are_reachable():
    assert assess_incident(incident(severity="Critical", affected_population=1000, vulnerable_people=200, medical_needs=50)).risk_level == RiskLevel.critical
    assert assess_incident(incident(severity="High", affected_population=500, vulnerable_people=50, medical_needs=20)).risk_level == RiskLevel.high
    assert assess_incident(incident(severity="Medium", affected_population=200, vulnerable_people=10, medical_needs=5)).risk_level == RiskLevel.medium
    assert assess_incident(incident(severity="Low", affected_population=0, vulnerable_people=0, medical_needs=0, disaster_type="Other")).risk_level == RiskLevel.low


def test_missing_values_are_excluded_and_marked():
    result = assess_incident(incident(affected_population=None, vulnerable_people=None, medical_needs=None))
    assert result.assessment_status == AssessmentStatus.incomplete
    assert result.limitations
    assert all(factor.points == 0 for factor in result.factors if not factor.available)


def test_invalid_and_unsupported_values_do_not_add_points():
    result = assess_incident(incident(disaster_type="Alien", affected_population=-5, severity="Unknown"))
    assert result.risk_score < 100
    assert result.assessment_status == AssessmentStatus.incomplete
    assert any("unsupported" in limitation for limitation in result.limitations)


def test_prioritization_sorts_descending_and_ties_by_id():
    results = prioritize_incidents([incident(3, severity="Low"), incident(1, severity="Critical", affected_population=1000, vulnerable_people=200, medical_needs=50), incident(2, severity="Low")])
    assert [result.incident_id for result in results] == [1, 2, 3]
    assert [result.rank for result in results] == [1, 2, 3]


def test_risk_api_returns_ranked_assessments(client):
    response = client.get("/api/risk-assessment/incidents")
    assert response.status_code == 200
    assert response.json() == []
    assert "/api/risk-assessment/incidents" in client.get("/openapi.json").json()["paths"]
