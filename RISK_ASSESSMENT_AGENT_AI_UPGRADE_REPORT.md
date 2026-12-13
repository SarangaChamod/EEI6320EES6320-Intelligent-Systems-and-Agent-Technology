# Risk Assessment Agent AI Upgrade Report

Date: 2026-12-13

## Scope

Agent 2 now attempts a Gemini-based assessment while preserving the existing deterministic scoring calculation as a controlled fallback. Agent 1 incident creation/monitoring and Agent 3 resource allocation were not redesigned or given new persistence behavior.

## Implemented

- Added strict Gemini risk-assessment adapter with environment-only API key/model settings.
- Added validated risk response fields: priority score/reason, impact assessment, risk factors, missing information, resource recommendations, confidence, and assessment source.
- Preserved `risk_score`, factors, limitations, ranking compatibility, and the existing deterministic scoring weights/thresholds.
- Enforced local incident identity and population-consistency checks after Gemini output; missing or contradictory essentials force `Needs information`.
- Added explicit fallback source labeling (`fallback`) so fallback output is never presented as Gemini output.
- Extended the existing incident details UI to show source, confidence, priority reasoning, impact, limitations, and recommendations without changing the approved layout.
- Added mocked tests for valid/invalid Gemini responses, provider failure, contradiction protection, and Agent 2 → Agent 3-compatible recommendations.

## Files changed

- `backend/app/services/gemini_risk.py`
- `backend/app/services/risk_assessment.py`
- `backend/app/schemas/risk_assessment.py`
- `backend/app/api/routes/risk_assessment.py`
- `backend/tests/test_risk_assessment.py`
- `frontend/components/incidents/incident-management.tsx`

## Verification

| Check | Command | Result |
|---|---|---|
| Backend regression | `backend/.venv/Scripts/python.exe -m pytest tests -q` | **66 passed** |
| Database regression | `PYTHONPATH=<project root> backend/.venv/Scripts/python.exe -m pytest tests -q` from `database` | **18 passed** |
| Frontend tests | `npm test` | **12 passed** |
| TypeScript | `npm run typecheck` | **PASS** |
| Production build | `npm run build` | **PASS** |

## Reliability and safety

Gemini responses are parsed as JSON and validated with Pydantic. HTTP errors, timeouts, malformed provider payloads, invalid enum values, invalid quantities, and mismatched incident IDs are rejected into the controlled deterministic fallback. API keys remain backend-only. Recommendations are advisory; Agent 3 retains responsibility for confirmation and allocation.

## Limitations

- Live Gemini was not called during automated verification to avoid consuming paid credits and to keep tests deterministic. The configured provider path is covered with mocked HTTP responses.
- The existing AI provider can be temporarily unavailable; in that case the response is intentionally marked `assessment_source: fallback` with reduced confidence.
- Risk assessments are computed on request and are not persisted as a separate database record; original incident data remains unchanged.

## Verdict

**PASS**
