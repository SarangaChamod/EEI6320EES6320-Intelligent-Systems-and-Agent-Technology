# Extreme QA Audit: Risk Assessment Agent

Date: 2026-12-13  
Audit mode: independent, evidence-driven, no application source changes

## Verdict

**FAIL — 2 findings require remediation.**

The deterministic scoring calculations match the documented simulation rules for all 10 independently calculated scenarios. API ranking, recalculation after updates, deletion exclusion, tie-breaking, and canonical database preservation passed. The audit found two behavior defects around incomplete and contradictory data that prevent a clean pass.

## Scope and evidence

The audit inspected the actual Risk Assessment Agent service, Pydantic schemas, FastAPI routes, incident model integration, frontend Incident Register integration, existing tests, and environment configuration. Probes used `qa/risk-assessment-audit/audit_probe.py` with an isolated temporary SQLite database for create/update/delete experiments. No Gemini or other external API call was made. The canonical database was read for a before/after SHA-256 comparison and was never written.

Evidence: [`qa/risk-assessment-audit/audit-results.json`](qa/risk-assessment-audit/audit-results.json)

Canonical database SHA-256 before and after: `accc48fa615e2f1870d5d144933d06598bd7dde535172faad4a2f5b572f5bae6` (unchanged).

## Architecture observed

- `backend/app/services/risk_assessment.py` contains the deterministic scoring and ranking logic. It uses five factors: disaster type, affected population, vulnerable people, medical needs, and severity.
- `backend/app/schemas/risk_assessment.py` validates response shape, bounded score, risk level, assessment status, factor contributions, and limitations.
- `backend/app/api/routes/risk_assessment.py` exposes read-only `GET /api/risk-assessment/incidents` and `GET /api/risk-assessment/incidents/{incident_id}`. Results are calculated from current ORM records and not persisted.
- `frontend/components/incidents/incident-management.tsx` requests assessments, sorts the register by score, displays score/level badges, and shows factor explanations and limitations in the details dialog.
- Existing incident and monitoring APIs remain separate; no external AI service is used for risk calculation.

## Scoring verification

The independent calculation used the documented weights and thresholds: type 20, population 30, vulnerable people 20, medical needs 20, severity 20; complete-data normalization is points divided by 110 times 100; thresholds are Critical >=80, High >=60, Medium >=35, Low <35.

| Scenario | Expected score | Actual score | Expected level | Actual level | Result |
|---|---:|---:|---|---|---|
| Severe flood / large population | 95.45 | 95.45 | Critical | Critical | PASS |
| Landslide / vulnerable people | 60.00 | 60.00 | High | High | PASS |
| Urgent medical assistance | 45.45 | 45.45 | Medium | Medium | PASS |
| Low impact | 11.82 | 11.82 | Low | Low | PASS |
| Multiple high factors | 85.45 | 85.45 | Critical | Critical | PASS |
| Missing population | 56.25 | 56.25 | Medium | Medium | PASS, marked Needs information |
| Missing severity | 47.78 | 47.78 | Medium | Medium | PASS, marked Needs information |
| Contradictory vulnerable count | 50.00 | 50.00 | Medium | Medium | **Finding RA-002** |
| Extreme population (`10^100`) | 68.18 | 68.18 | High | High | PASS for direct service handling |
| Minimal information | 0.00 | 0.00 | Low | Low | PASS, marked Needs information |

Boundary, rounding, deterministic repeatability, score range, and all four levels passed. The extreme direct-service value is not accepted by the incident write schema because the existing API bounds integers to SQLite range; the internal service itself treats it as a valid integer bucket value.

## Findings

### RA-001 — Incomplete incidents receive normal-looking risk levels and participate in ranking

Severity: **High**  
Status: Open

**Evidence:** With only the available factors, an incident missing population still receives `risk_score: 56.25`, `risk_level: "Medium"`; one missing severity receives `47.78 / Medium`; an incident with only a supported type and severity can receive a high or critical level after denominator reduction. The response does include `assessment_status: "Needs information"` and limitations, but the list endpoint and frontend table still present the numeric score and level as the primary ranking signal.

**Impact:** An incomplete incident can outrank a complete incident and be treated as a comparable operational priority. The requirement says missing information must not produce misleading scores and incomplete incidents must be clearly distinguished.

**Reproduction:** Call `assess_incident` or `GET /api/risk-assessment/incidents/{id}` for an incident with `affected_population = null` or `severity = null`; observe the non-null risk level and ranked list entry.

**Recommendation:** Keep the provisional calculation for transparency, but make incomplete assessments explicitly non-comparable in prioritization (or cap/withhold the operational level), and surface an incomplete badge directly in the ranked table. Preserve the factor-level explanation.

### RA-002 — Contradictory population relationships are accepted as complete

Severity: **Medium**  
Status: Open

**Evidence:** An incident with `affected_population = 1` and `vulnerable_people = 1000` returns `risk_score: 50.0`, `risk_level: "Medium"`, and `assessment_status: "Complete"` with no limitation. The same service accepts medical needs greater than affected population without a contradiction warning.

**Impact:** Impossible or contradictory incident data can be presented as a complete assessment, undermining the explanation and ranking trustworthiness.

**Recommendation:** Add consistency checks for vulnerable people and medical needs against affected population. Mark the assessment `Needs information` with a clear contradiction limitation; do not silently clamp or rewrite the values.

## Adversarial results

- Negative, decimal, boolean, string, null, and missing factor values were excluded from the relevant factor and marked with limitations; they did not add points.
- Unsupported or empty disaster types were excluded and marked with limitations.
- Zero values were treated as valid low-impact values, distinct from missing values.
- Very large integer values were bounded by the existing incident write API; direct service calls bucketed them at the maximum range.
- Identical inputs returned identical assessments.
- Vulnerable counts greater than affected population were not rejected or marked, producing RA-002.

## Prioritization and mutation results

- Ranking sorted scores descending and used ascending incident ID for equal-score ties.
- Adding an isolated incident did not change existing canonical records.
- Updating an incident through the existing API changed its subsequent assessment (`18.18` to `59.09` in the isolated probe).
- Deleted incidents disappeared from subsequent prioritization results.
- No pagination or filtering exists on the endpoint; pagination/filter behavior was therefore **NOT TESTED / NOT APPLICABLE**, rather than claimed as passing.
- The canonical database hash and original table counts were unchanged.

## Verification executed

- Independent audit probe: scoring table, adversarial values, API create/update/delete, ranking, and hash preservation completed.
- Existing backend suite: 52 passed.
- Database suite: 18 passed.
- Frontend suite: 11 passed.
- TypeScript validation: passed.
- Production frontend build: passed.
- OpenAPI route registration: passed.
- Browser-level audit and formal load/soak testing: **NOT TESTED** in this audit run.

## Preserved scope

No application source, database record, approved UI design, Gemini integration, or unrelated agent was modified during this initial audit. Resource Allocation Agent work remains out of scope.
