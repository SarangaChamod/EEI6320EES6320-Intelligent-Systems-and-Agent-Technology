# Resource Allocation Agent QA Report

Date: 2026-12-13
Scope: Stage 4 Resource Allocation Agent only

## Features implemented

- Reused the existing `resources`, `resource_allocations`, `backup_resource_requests`, `districts`, and `incidents` tables.
- Added resource inventory CRUD with supported types: Rescue Teams, Ambulances, Boats, and Medical Units.
- Exposed derived `allocated_quantity` so every response satisfies `available + allocated = total` without a second mutable counter.
- Added deterministic local allocation recommendations using disaster type, severity, affected population, medical needs, and vulnerable people.
- Added deterministic regional backup selection from existing districts, showing source and destination districts and remaining shortages.
- Kept recommendations read-only until an explicit confirmation action.
- Added atomic availability-decrement confirmation, duplicate-resource validation, backup request records, and safe release operations.
- Integrated the existing Resources page with the API while preserving the approved layout, components, colors, and typography.

## Files created or modified

- `database/models/resource.py`
- `backend/app/schemas/resource_allocation.py`
- `backend/app/services/resource_allocation.py`
- `backend/app/api/routes/resource_allocation.py`
- `backend/app/api/router.py`
- `backend/tests/test_resource_allocation.py`
- `frontend/components/resources/resource-management.tsx`
- `frontend/app/page.tsx`
- `frontend/test/resource-management.test.tsx`
- `qa/resource-allocation-audit/audit_probe.py`
- `qa/resource-allocation-audit/rerun-2026-12-13/audit-results.json`

No migration was required: the existing schema already contained the resource, allocation, and backup-request tables. No incident records or the standalone HTML prototype were modified.

## API endpoints

- `GET /api/resources`
- `POST /api/resources`
- `PUT /api/resources/{resource_id}`
- `GET /api/resource-allocation/recommendations/{incident_id}`
- `GET /api/resource-allocation/allocations/{incident_id}`
- `POST /api/resource-allocation/confirm`
- `POST /api/resource-allocation/{allocation_id}/release`

All routes are present in the generated OpenAPI document.

## Allocation rules

Requirements are deterministic and explainable:

- Rescue Teams: one per 250 affected people, scaled by severity.
- Ambulances: one per five medical needs, with a minimum for Critical/High incidents.
- Boats: the same affected-population rule for Flood incidents; zero otherwise.
- Medical Units: medical needs and vulnerable people mapped to transparent 20-person planning units.

Local inventory is consumed conceptually first, then backup candidates are selected in stable district/resource-ID order. Recommendations never mutate inventory. Confirmation performs an atomic `available_quantity >= requested` update, so concurrent writes cannot over-allocate a resource. Release restores availability once and rejects duplicate release.

## Automated test results

Focused backend Resource Allocation tests: **6 passed**.

Focused frontend Resource Allocation workflow test: **1 passed**.

Full regression commands and results:

| Area | Command | Result |
|---|---|---|
| Backend, including Incident Management, Monitoring, Risk Assessment, and Resource Allocation | From `backend`: `.\\.venv\\Scripts\\python.exe -m pytest tests -q` | **61 passed** |
| Database | From `database`: `$env:PYTHONPATH='D:\\Degree\\4year 2sem\\EEI6320EES6320 Intelligent Systems and Agent Technology'; ..\\backend\\.venv\\Scripts\\python.exe -m pytest tests -q` | **18 passed** |
| Frontend | From `frontend`: `npm test` | **12 passed** (4 files) |
| TypeScript | From `frontend`: `npm run typecheck` | **PASS** |
| Production frontend | From `frontend`: `npm run build` | **PASS** (Next.js 15.5.29) |
| OpenAPI registration | `create_app().openapi()` route assertion | **PASS** |

## Independent QA probe

The independent probe [`qa/resource-allocation-audit/audit_probe.py`](qa/resource-allocation-audit/audit_probe.py) used a temporary SQLite database and independently verified:

- all supported resource types are represented;
- local resources are recommended before backups;
- multiple backup districts are deterministic;
- recommendation generation does not mutate inventory;
- source and destination districts are recorded;
- over-allocation returns `409`;
- release restores availability;
- quantity invariants hold;
- invalid incident IDs return `404`;
- canonical database hash is unchanged.

Evidence: [`qa/resource-allocation-audit/rerun-2026-12-13/audit-results.json`](qa/resource-allocation-audit/rerun-2026-12-13/audit-results.json), with `all_checks_ok: true`.

## Database integrity

The canonical database was read-only during QA. SHA-256 before and after verification:
`accc48fa615e2f1870d5d144933d06598bd7dde535172faad4a2f5b572f5bae6`.

Final canonical counts are unchanged: 5 districts, 3 incidents, 4 resources, 0 allocations, and 0 backup requests. No resource row violates its available/total constraint.

## Known limitations

- Resource requirements are deterministic academic simulation rules, not a certified emergency-planning standard.
- The UI currently supports inventory viewing, recommendation generation, and confirmation; resource CRUD remains available through the API rather than a separate edit dialog.
- Formal load/soak testing, multi-browser certification, screen-reader certification, and production deployment testing were not performed.

## Unresolved defects

None within the Stage 4 scope.

## Final QA verdict

**PASS**
