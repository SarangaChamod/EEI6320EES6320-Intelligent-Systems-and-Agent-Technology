from unittest.mock import Mock

from app.schemas.monitoring import DisasterExtraction
from app.services.fallback_monitoring import extract_with_fallback
from app.services.gemini import GeminiService, GeminiUnavailable


def test_fallback_extracts_flood_report_without_inventing_values():
    result = extract_with_fallback("A severe flood affected around 250 people in Kelaniya, Gampaha. 20 elderly people need evacuation and 5 require medical assistance.")
    assert result.disaster_type == "Flood"
    assert result.district == "Gampaha"
    assert result.affected_population == 250
    assert result.medical_needs == 5
    assert result.vulnerable_people == 20
    assert result.location == "Kelaniya"


def test_fallback_handles_incomplete_report():
    result = extract_with_fallback("There is a landslide near the highway.")
    assert result.disaster_type == "Landslide"
    assert result.affected_population is None
    assert result.medical_needs is None
    assert result.assumptions


def test_fallback_parses_common_number_words():
    result = extract_with_fallback("Three people require medical assistance.")
    assert result.medical_needs == 3


def test_gemini_requires_configuration():
    try:
        GeminiService(api_key=None).extract("flood")
    except GeminiUnavailable as exc:
        assert "unavailable" in str(exc).lower() or "configured" in str(exc).lower()
    else:
        raise AssertionError("Expected GeminiUnavailable")


def test_api_returns_explicit_fallback(client):
    response = client.post("/api/monitoring/analyze", json={"report": "A landslide affected 40 people in Kegalle."})
    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "fallback"
    assert body["original_report"].startswith("A landslide")
    assert body["extraction"]["affected_population"] == 40


def test_api_rejects_empty_and_oversized_reports(client):
    assert client.post("/api/monitoring/analyze", json={"report": ""}).status_code == 422
    assert client.post("/api/monitoring/analyze", json={"report": "x" * 10001}).status_code == 422


def test_gemini_invalid_response_is_rejected():
    service = GeminiService(api_key="secret")
    fake = Mock()
    fake.raise_for_status.return_value = None
    fake.json.return_value = {"candidates": [{"content": {"parts": [{"text": '{"unknown": true}'}]}}]}
    import app.services.gemini as module
    original = module.httpx.post
    module.httpx.post = lambda *args, **kwargs: fake
    try:
        try:
            service.extract("report")
        except GeminiUnavailable:
            pass
        else:
            raise AssertionError("Expected invalid Gemini output to be rejected")
    finally:
        module.httpx.post = original


def test_gemini_valid_response_is_validated():
    service = GeminiService(api_key="secret")
    fake = Mock()
    fake.raise_for_status.return_value = None
    fake.json.return_value = {"candidates": [{"content": {"parts": [{"text": '{"disaster_type":"Flood","location":"Kelaniya","district":"Gampaha","affected_population":250,"severity_indicators":["severe"],"medical_needs":5,"vulnerable_people":20,"observations":[],"assumptions":[]}'}]}}]}
    import app.services.gemini as module
    original = module.httpx.post
    module.httpx.post = lambda *args, **kwargs: fake
    try:
        result = service.extract("report")
        assert isinstance(result, DisasterExtraction)
        assert result.affected_population == 250
    finally:
        module.httpx.post = original
