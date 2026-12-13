# Risk Assessment Agent Remediation and QA Re-audit

Date: 2026-12-13
Scope: RA-001 and RA-002 only

## Original findings

The independent report [`RISK_ASSESSMENT_QA_AUDIT.md`](RISK_ASSESSMENT_QA_AUDIT.md) confirmed:

- **RA-001 (High):** incomplete assessments received normal-looking risk levels and were included in operational prioritization as if directly comparable.
- **RA-002 (Medium):** vulnerable-people and medical-needs values greater than the affected population were accepted as complete assessments.

The original report's scoring scenarios otherwise matched the documented simulation rules.

## Changes made

- `backend/app/services/risk_assessment.py`
  - Added non-mutating consistency checks for vulnerable people and medical needs.
  - Contradictions append explicit limitations and therefore produce `Needs information`.
  - Changed prioritization to place complete assessments first; incomplete assessments remain visible, are ordered deterministically by incident ID, and are not compared by provisional score.
  - Existing factor points, provisional scores, thresholds, weights, and explanations are unchanged.
- `frontend/components/incidents/incident-management.tsx`
  - Applied the same complete-first ordering for the ranked table.
  - Added an obvious `Needs information` indicator and exposed assessment status in details.
- `backend/tests/test_risk_assessment.py` and `frontend/test/incidents.test.tsx`
  - Added focused regression coverage for ranking, deterministic incomplete ordering, score preservation, consistency boundaries, original-value preservation, and the UI indicator.
- `qa/risk-assessment-audit/re_audit_probe.py`
  - Added an isolated-database independent re-audit harness.
- Evidence: [`qa/risk-assessment-audit/rerun-2026-12-13/re-audit-results.json`](qa/risk-assessment-audit/rerun-2026-12-13/re-audit-results.json)

No scoring weight or threshold changed. No original incident record was edited, and the approved UI structure/styles were retained.

## RA-001 verification

Independent probes and focused tests verified that:

- a complete low-scoring incident ranks before an incomplete incident with a provisional score of 100;
- incomplete provisional scores are preserved in the assessment response;
- multiple incomplete incidents have deterministic incident-ID ordering;
- incomplete records remain visible and are explicitly labelled `Needs information` in the ranked table;
- complete and incomplete records are not treated as directly comparable operational priorities.

## RA-002 verification

Independent probes and focused tests verified:

- vulnerable people equal to affected population: complete;
- medical needs equal to affected population: complete;
- either value greater than affected population: `Needs information` with a clear limitation;
- both contradictions together: both limitations are reported;
- missing affected population: no contradiction is inferred;
- zero population with non-contradictory values: accepted according to existing scoring rules;
- original values remain unchanged (`affected=10`, `vulnerable=11`, `medical=12` in the adversarial case).

## Focused independent re-audit

The exact original failing scenarios were rerun independently using an isolated temporary SQLite database. All checks passed:

- complete-before-incomplete ranking: PASS;
- provisional score preservation: PASS;
- deterministic incomplete ordering: PASS;
- contradiction detection/status/limitations: PASS;
- missing-population handling: PASS;
- valid complete score and explanations unchanged: PASS;
- isolated API create/update/recalculate/delete lifecycle: PASS;
- canonical database unchanged: PASS.

The evidence records `all_checks_ok: true`. The canonical database SHA-256 was unchanged:
`accc48fa615e2f1870d5d144933d06598bd7dde535172faad4a2f5b572f5bae6`.

## Full regression results

Commands executed and results:

| Area | Command | Result |
|---|---|---|
| Backend (Incident Management, Monitoring, Risk Assessment and shared tests) | From `backend`: `.\\.venv\\Scripts\\python.exe -m pytest tests -q` | **55 passed** |
| Database | From `database`: `$env:PYTHONPATH='D:\\Degree\\4year 2sem\\EEI6320EES6320 Intelligent Systems and Agent Technology'; ..\\backend\\.venv\\Scripts\\python.exe -m pytest tests -q` | **18 passed** |
| Frontend | `npm test` | **11 passed** (3 files) |
| TypeScript | `npm run typecheck` | **PASS** |
| Production frontend | `npm run build` | **PASS** (Next.js 15.5.29) |
| API registration | `create_app().openapi()` route assertion | **PASS** |

The backend total includes the existing Incident Management and Disaster Monitoring Agent coverage as well as Risk Assessment coverage. No external provider was required.

## Database integrity

The canonical database was used only for read-only verification. It still contains 3 incident rows with IDs `[2, 3, 4]` and 5 districts. The before/after SHA-256 is identical, and all destructive API probes used an isolated temporary database.

## Remaining limitations

- Risk values remain deterministic simulation outputs, not a validated real-world emergency model.
- Formal load/soak testing, multi-browser certification, screen-reader certification, and production deployment testing were not part of this focused remediation.
- Incomplete assessments remain visible by design, but require human review before operational use.

## Unresolved defects

None within the strict RA-001/RA-002 scope.

## Final verdict

**PASS**
