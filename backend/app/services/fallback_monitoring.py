import re

from app.schemas.monitoring import DisasterExtraction


_NUMBER = r"(?P<number>\d{1,18}(?:,\d{3})*)"


def _number(pattern: str, text: str) -> int | None:
    match = re.search(pattern, text, re.IGNORECASE)
    if not match:
        return None
    return int(match.group("number").replace(",", ""))


def extract_with_fallback(report: str) -> DisasterExtraction:
    lower = report.lower()
    kind = next((name for name in ("Flood", "Landslide", "Storm", "Drought", "Earthquake", "Fire") if name.lower() in lower), None)
    affected = _number(rf"(?:around|about|approximately|nearly|over|affect(?:ed|ing)?|impact(?:ed|ing)?)\s+{_NUMBER}\s+(?:people|persons|residents)", report)
    affected = affected if affected is not None else _number(rf"{_NUMBER}\s+(?:people|persons|residents)\s+(?:affected|impacted)", report)
    medical = _number(rf"{_NUMBER}\s+(?:people|persons|patients)?\s*(?:require|need|needing)\s+medical", report)
    vulnerable = _number(rf"{_NUMBER}\s+(?:people|persons)?\s*(?:elderly|children|pregnant|vulnerable|disabled)", report)
    district = next((name for name in ("Colombo", "Gampaha", "Kalutara", "Kegalle", "Ratnapura") if re.search(rf"\b{name}\b", report, re.I)), None)
    location = None
    location_match = re.search(r"\bin\s+([A-Za-z][A-Za-z .'-]{1,80}?)(?:,\s*(?:Colombo|Gampaha|Kalutara|Kegalle|Ratnapura)\b|\.|\s+has\b|\s+is\b|$)", report, re.I)
    if location_match:
        location = location_match.group(1).strip(" ,.")
    indicators: list[str] = []
    for phrase in ("severe", "critical", "houses underwater", "roads blocked", "evacuation", "missing", "injured", "displaced"):
        if phrase in lower:
            indicators.append(phrase)
    observations = [sentence.strip() for sentence in re.split(r"(?<=[.!?])\s+", report.strip()) if sentence.strip()][:30]
    assumptions: list[str] = []
    if location is None and district:
        assumptions.append("Location was not stated; district was extracted from the report.")
    if affected is None:
        assumptions.append("Affected population was not stated.")
    return DisasterExtraction(
        disaster_type=kind,
        location=location,
        district=district,
        affected_population=affected,
        severity_indicators=indicators,
        medical_needs=medical,
        vulnerable_people=vulnerable,
        observations=observations,
        assumptions=assumptions,
    )
