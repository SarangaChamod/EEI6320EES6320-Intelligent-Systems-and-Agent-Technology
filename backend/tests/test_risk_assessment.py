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


def test_incomplete_assessments_are_visible_but_rank_after_complete():
    incomplete = incident(1, disaster_type="Landslide", affected_population=None, vulnerable_people=None, medical_needs=None, severity="Critical")
    complete = incident(2, disaster_type="Other", affected_population=0, vulnerable_people=0, medical_needs=0, severity="Low")
    results = prioritize_incidents([incomplete, complete])
    assert results[0].incident_id == 2
    assert results[0].assessment_status == AssessmentStatus.complete
    assert results[1].incident_id == 1
    assert results[1].assessment_status == AssessmentStatus.incomplete
    assert results[1].risk_score == 100


def test_multiple_incomplete_assessments_have_deterministic_order():
    results = prioritize_incidents([incident(3, affected_population=None), incident(1, affected_population=None), incident(2, severity=None)])
    assert [result.incident_id for result in results] == [1, 2, 3]


def test_population_consistency_boundaries_and_original_values():
    equal = incident(1, affected_population=10, vulnerable_people=10, medical_needs=10)
    equal_result = assess_incident(equal)
    assert equal_result.assessment_status == AssessmentStatus.complete
    assert equal.vulnerable_people == 10 and equal.medical_needs == 10

    contradictory = incident(2, affected_population=10, vulnerable_people=11, medical_needs=12)
    result = assess_incident(contradictory)
    assert result.assessment_status == AssessmentStatus.incomplete
    assert any("Vulnerable people" in item for item in result.limitations)
    assert any("Medical needs" in item for item in result.limitations)
    assert contradictory.affected_population == 10 and contradictory.vulnerable_people == 11 and contradictory.medical_needs == 12

    missing_population = incident(3, affected_population=None, vulnerable_people=11, medical_needs=12)
    missing_result = assess_incident(missing_population)
    assert not any("cannot exceed" in item for item in missing_result.limitations)

    zero = incident(4, affected_population=0, vulnerable_people=0, medical_needs=0)
    assert assess_incident(zero).assessment_status == AssessmentStatus.complete


def test_risk_api_returns_ranked_assessments(client):
    response = client.get("/api/risk-assessment/incidents")
    assert response.status_code == 200
    assert response.json() == []
    assert "/api/risk-assessment/incidents" in client.get("/openapi.json").json()["paths"]
