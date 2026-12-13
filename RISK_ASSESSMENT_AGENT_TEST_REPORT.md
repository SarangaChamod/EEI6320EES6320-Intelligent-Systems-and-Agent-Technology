# Risk Assessment Agent Test Report

Date: 2026-12-13

## Implemented functionality

- Added a deterministic, rule-based Risk Assessment Agent over existing incident records.
- Added read-only assessment APIs; scores are calculated from current database values and are not persisted or used to rewrite incident rows.
- Added deterministic prioritization with descending risk score and incident ID as the tie-breaker.
- Added on-demand recalculation, priority ordering, score/level badges, factor explanations, and missing-information limitations to the existing Incident Register UI.
- Existing Incident Management and Disaster Monitoring workflows remain in place.

## Simulation scoring rules

These are transparent academic simulation rules, not officially validated disaster-management standards.

| Factor | Maximum | Rules |
|---|---:|---|
| Disaster type | 20 | Landslide 20; Flood/Storm 15; Other 8 |
| Affected population | 30 | 0–49: 0; 50–199: 8; 200–499: 16; 500–999: 24; 1000+: 30 |
| Vulnerable people | 20 | 0: 0; 1–9: 5; 10–49: 10; 50–199: 15; 200+: 20 |
| Medical needs | 20 | 0: 0; 1–4: 5; 5–19: 10; 20–49: 15; 50+: 20 |
| Severity | 20 | Critical 20; High 15; Medium 10; Low 5 |

For complete data, the normalized score is `sum(points) / 110 * 100`. When a factor is missing or invalid, it receives no points and is excluded from the denominator; the response is marked `Needs information` and explains the limitation. This avoids silently treating missing values as zero while keeping the result bounded from 0 to 100.

Thresholds: Critical >= 80, High >= 60, Medium >= 35, Low < 35.

## API endpoints

- `GET /api/risk-assessment/incidents`: calculates and returns all incidents in priority order.
- `GET /api/risk-assessment/incidents/{incident_id}`: calculates one current assessment.

Each response includes `risk_score`, `risk_level`, `assessment_status`, per-factor points/explanations, and `limitations`. Prioritized responses also include rank, title, location, and disaster type.

## Verification

- Full backend suite: **52 passed**.
- Database regression suite: **18 passed**.
- Frontend suite: **11 passed** across 3 files.
- TypeScript validation: **passed**.
- Production frontend build: **passed**.
- Focused scoring, boundaries, missing values, unsupported values, deterministic ties, API registration, UI ranking, explanations, and recalculation workflow: **passed**.
- Existing Incident Management and Disaster Monitoring regression tests: **passed** as part of the suites above.

## Known limitations

- Scores are simulation rules for the academic project and are not emergency-service standards.
- The existing incident schema has a single severity field; separate raw severity indicators are not stored in the database, so the agent uses the incident's validated severity value.
- Assessments are recalculated on read and are intentionally not persisted, so historical score snapshots are not retained.
- Incomplete incidents receive a clearly marked provisional assessment and should be reviewed before operational use.

## Unresolved defects

None found in the executed tests.
