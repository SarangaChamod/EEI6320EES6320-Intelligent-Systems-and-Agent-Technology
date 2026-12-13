import json
import os
from typing import Any

import httpx

from app.core.config import get_settings
from app.schemas.monitoring import DisasterExtraction


class GeminiUnavailable(RuntimeError):
    pass


class GeminiService:
    def __init__(self, api_key: str | None = None, timeout: float = 12.0) -> None:
        settings = get_settings()
        self.api_key = api_key or settings.gemini_api_key or os.getenv("GEMINI_API_KEY")
        self.timeout = timeout
        self.model = os.getenv("GEMINI_MODEL", settings.gemini_model)

    def extract(self, report: str) -> DisasterExtraction:
        if not self.api_key:
            raise GeminiUnavailable("Gemini is not configured")
        prompt = ("Extract only facts present in this disaster report. Return JSON with exactly these keys: "
                  "disaster_type, location, district, affected_population, severity_indicators, medical_needs, "
                  "vulnerable_people, observations, assumptions. Use null or [] when unavailable; never invent facts. "
                  f"Report: {report}")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        try:
            response = httpx.post(url, headers={"x-goog-api-key": self.api_key}, json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json"}}, timeout=self.timeout)
            response.raise_for_status()
            payload: Any = response.json()
            text = payload["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(text)
            return DisasterExtraction.model_validate(parsed)
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise GeminiUnavailable("Gemini returned an unavailable or invalid response") from exc
