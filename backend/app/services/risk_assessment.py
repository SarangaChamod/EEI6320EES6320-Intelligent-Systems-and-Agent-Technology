from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

from app.schemas.risk_assessment import (
    AssessmentSource,
    AssessmentStatus,
    PrioritizedRiskAssessment,
    RiskAssessmentResponse,
    RiskFactorContribution,
    RiskLevel,
    ResourceRecommendation,
)
from app.services.gemini_risk import GeminiRiskAssessmentService, GeminiRiskUnavailable


@dataclass(frozen=True)
class ScoringRule:
    name: str
    max_points: float


# Academic simulation rules, deliberately explicit and not an official emergency standard.
SCORING_RULES = (
    ScoringRule("Disaster type", 20),
    ScoringRule("Affected population", 30),
    ScoringRule("Vulnerable people", 20),
    ScoringRule("Medical needs", 20),
    ScoringRule("Severity", 20),
)
TOTAL_MAX_POINTS = sum(rule.max_points for rule in SCORING_RULES)


def _bucket(value: Any, thresholds: tuple[tuple[int, float], ...]) -> float:
    for minimum, points in reversed(thresholds):
        if value >= minimum:
            return points
    return 0.0


def _number(value: Any) -> int | None:
    if value is None or isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def assess_incident(incident: Any) -> RiskAssessmentResponse:
    factors: list[RiskFactorContribution] = []
    limitations: list[str] = []

    disaster_type = getattr(incident, "disaster_type", None)
    type_points = {"Flood": 15.0, "Landslide": 20.0, "Storm": 15.0, "Other": 8.0}.get(disaster_type)
    if type_points is None:
        limitations.append("Disaster type is missing or unsupported; its factor was excluded.")
    factors.append(RiskFactorContribution(name="Disaster type", value=disaster_type, points=type_points or 0, max_points=20, available=type_points is not None, explanation=f"{disaster_type or 'Unknown'} contributes {type_points or 0:g}/20 simulation points."))

    values = (("Affected population", getattr(incident, "affected_population", None), ((0, 0), (50, 8), (200, 16), (500, 24), (1000, 30)), 30), ("Vulnerable people", getattr(incident, "vulnerable_people", None), ((0, 0), (1, 5), (10, 10), (50, 15), (200, 20)), 20), ("Medical needs", getattr(incident, "medical_needs", None), ((0, 0), (1, 5), (5, 10), (20, 15), (50, 20)), 20))
    for name, raw, thresholds, maximum in values:
        value = _number(raw)
        points = _bucket(value, thresholds) if value is not None else 0.0
        if value is None:
            limitations.append(f"{name} is missing or invalid; its factor was excluded.")
        factors.append(RiskFactorContribution(name=name, value=value, points=points, max_points=maximum, available=value is not None, explanation=f"{name} contributes {points:g}/{maximum:g} simulation points." if value is not None else f"{name} is unavailable; no points were assigned."))

    known_values = {factor.name: factor.value for factor in factors}
    population = known_values["Affected population"]
    vulnerable = known_values["Vulnerable people"]
    medical = known_values["Medical needs"]
    if isinstance(population, int) and isinstance(vulnerable, int) and vulnerable > population:
        limitations.append(f"Vulnerable people ({vulnerable}) cannot exceed affected population ({population}).")
    if isinstance(population, int) and isinstance(medical, int) and medical > population:
        limitations.append(f"Medical needs ({medical}) cannot exceed affected population ({population}).")

    severity = getattr(incident, "severity", None)
    severity_points = {"Critical": 20.0, "High": 15.0, "Medium": 10.0, "Low": 5.0}.get(severity)
    if severity_points is None:
        limitations.append("Severity is missing or unsupported; its factor was excluded.")
    factors.append(RiskFactorContribution(name="Severity", value=severity, points=severity_points or 0, max_points=20, available=severity_points is not None, explanation=f"{severity or 'Unknown'} contributes {severity_points or 0:g}/20 simulation points."))

    available = [factor for factor in factors if factor.available]
    denominator = sum(factor.max_points for factor in available)
    raw_points = sum(factor.points for factor in available)
    score = round((raw_points / denominator) * 100, 2) if denominator else 0.0
    level = RiskLevel.critical if score >= 80 else RiskLevel.high if score >= 60 else RiskLevel.medium if score >= 35 else RiskLevel.low
    if limitations:
        limitations.insert(0, "Score is normalized over available factors; review missing information before operational use.")
    status = AssessmentStatus.incomplete if limitations else AssessmentStatus.complete
    return RiskAssessmentResponse(
        incident_id=int(getattr(incident, "id")), risk_score=score, priority_score=score,
        risk_level=level, assessment_status=status, factors=factors, limitations=limitations,
        priority_reason="Priority is based on the validated simulation score and available incident factors.",
        impact_assessment="Impact is estimated from affected population, vulnerability, medical needs, disaster type, and severity.",
        risk_factors=[factor.name for factor in factors if factor.available],
        missing_information=list(limitations),
        resource_recommendations=[], assessment_confidence=0.45 if limitations else 0.7,
        assessment_source=AssessmentSource.fallback,
    )


def _fallback_ai_response(incident: Any) -> RiskAssessmentResponse:
    """Return the existing deterministic assessment with an explicit fallback label."""
    result = assess_incident(incident)
    if result.assessment_status == AssessmentStatus.incomplete:
        return result.model_copy(update={"risk_level": RiskLevel.needs_information})
    return result


def assess_incident_ai(incident: Any, service: GeminiRiskAssessmentService | None = None) -> RiskAssessmentResponse:
    """Assess with Gemini when available, enforcing local integrity constraints."""
    fallback = _fallback_ai_response(incident)
    active = service or GeminiRiskAssessmentService()
    try:
        generated = active.assess(incident)
    except GeminiRiskUnavailable:
        return fallback

    if generated.incident_id != fallback.incident_id:
        return fallback
    missing = list(fallback.limitations)
    limitations = list(dict.fromkeys(missing + generated.missing_information))
    incomplete = bool(limitations) or generated.assessment_status == AssessmentStatus.incomplete or generated.risk_level == RiskLevel.needs_information
    if incomplete and "Score is normalized over available factors; review missing information before operational use." not in limitations:
        limitations.insert(0, "Review missing or contradictory information before operational use.")
    level = RiskLevel.needs_information if incomplete else generated.risk_level
    status = AssessmentStatus.incomplete if incomplete else AssessmentStatus.complete
    return generated.model_copy(update={
        "risk_level": level, "assessment_status": status, "limitations": limitations,
        "missing_information": limitations, "factors": fallback.factors,
        "risk_score": generated.priority_score, "assessment_source": AssessmentSource.gemini,
    })


def prioritize_incidents(incidents: Iterable[Any], assessor=assess_incident) -> list[PrioritizedRiskAssessment]:
    assessed = [(incident, assessor(incident)) for incident in incidents]
    # Complete assessments are operationally comparable; provisional assessments
    # remain visible but are always placed after them. Incomplete records are
    # ordered by incident ID only so provisional scores never compare them.
    assessed.sort(key=lambda pair: (pair[1].assessment_status != AssessmentStatus.complete, -pair[1].risk_score if pair[1].assessment_status == AssessmentStatus.complete else 0, pair[1].incident_id))
    return [PrioritizedRiskAssessment(**assessment.model_dump(), rank=index, title=str(getattr(incident, "title", "")), location=str(getattr(incident, "location", "")), disaster_type=str(getattr(incident, "disaster_type", ""))) for index, (incident, assessment) in enumerate(assessed, start=1)]


def rank_assessed_incidents(incidents: Iterable[Any]) -> list[PrioritizedRiskAssessment]:
    """Agent 2's ranking for both the incident register and allocation."""
    return prioritize_incidents(incidents, assessor=assess_incident_ai)
