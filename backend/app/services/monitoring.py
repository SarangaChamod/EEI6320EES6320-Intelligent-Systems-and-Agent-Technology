from app.schemas.monitoring import MonitoringResponse, MonitoringSource
from app.services.fallback_monitoring import extract_with_fallback
from app.services.gemini import GeminiService, GeminiUnavailable


def analyze_report(report: str, gemini: GeminiService | None = None) -> MonitoringResponse:
    active = gemini or GeminiService()
    try:
        extraction = active.extract(report)
        return MonitoringResponse(original_report=report, extraction=extraction, source=MonitoringSource.gemini, message="Report analyzed by Gemini. Review extracted fields before saving.")
    except GeminiUnavailable:
        extraction = extract_with_fallback(report)
        return MonitoringResponse(original_report=report, extraction=extraction, source=MonitoringSource.fallback, message="Gemini was unavailable; controlled fallback extraction was used. Review all fields before saving.")
