from __future__ import annotations

import json
import os
from typing import Any

import httpx

from app.core.config import get_settings
from app.schemas.risk_assessment import (
    RiskAssessmentResponse,
    RiskLevel,
)


class GeminiRiskUnavailable(RuntimeError):
    """Raised when Gemini cannot provide a valid risk assessment."""


class GeminiRiskAssessmentService:
    def __init__(self, api_key: str | None = None, timeout: float = 12.0) -> None:
        settings = get_settings()
        self.api_key = api_key or settings.gemini_api_key or os.getenv("GEMINI_API_KEY")
        self.timeout = timeout
        self.model = os.getenv("GEMINI_MODEL", settings.gemini_model)

    def assess(self, incident: Any) -> RiskAssessmentResponse:
        if not self.api_key:
            raise GeminiRiskUnavailable("Gemini is not configured")
        context = {
            "incident_id": int(incident.id),
            "disaster_type": incident.disaster_type,
            "location": incident.location,
            "district": getattr(getattr(incident, "district", None), "name", None),
            "affected_population": incident.affected_population,
            "vulnerable_people": incident.vulnerable_people,
            "medical_needs": incident.medical_needs,
            "severity": incident.severity,
            "title": incident.title,
            "description": getattr(incident, "description", None),
        }
        prompt = (
            "Assess this disaster incident for emergency coordination. Consider the full context, "
            "identify missing or contradictory information, and do not invent facts. Return JSON with "
            "exactly these keys: incident_id, priority_score (0-100), risk_level (Critical, High, "
            "Medium, Low, Needs Information), priority_reason, impact_assessment, risk_factors (array "
            "of strings), missing_information (array), resource_recommendations (array of objects with "
            "category, quantity or null, urgency, reason), assessment_confidence (0-1). "
            f"Incident: {json.dumps(context, ensure_ascii=True)}"
        )
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        try:
            response = httpx.post(
                url,
                headers={"x-goog-api-key": self.api_key},
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"responseMimeType": "application/json"},
                },
                timeout=self.timeout,
            )
            response.raise_for_status()
            payload: Any = response.json()
            text = payload["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(text)
            priority_score = parsed.pop("priority_score")
            risk_level = RiskLevel(parsed.pop("risk_level"))
            return RiskAssessmentResponse.model_validate({
                "incident_id": parsed.pop("incident_id"),
                "risk_score": priority_score,
                "priority_score": priority_score,
                "risk_level": risk_level,
                "assessment_status": "Needs information" if parsed.get("missing_information") or risk_level == RiskLevel.needs_information else "Complete",
                "factors": [],
                "limitations": parsed.get("missing_information", []),
                "priority_reason": parsed.pop("priority_reason"),
                "impact_assessment": parsed.pop("impact_assessment"),
                "risk_factors": parsed.pop("risk_factors"),
                "missing_information": parsed.pop("missing_information"),
                "resource_recommendations": parsed.pop("resource_recommendations"),
                "assessment_confidence": parsed.pop("assessment_confidence"),
                "assessment_source": "gemini",
            })
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise GeminiRiskUnavailable("Gemini returned an unavailable or invalid response") from exc
