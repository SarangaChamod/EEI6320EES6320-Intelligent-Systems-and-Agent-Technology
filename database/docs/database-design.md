# Database Design

## Architecture

The foundation uses SQLite with SQLAlchemy 2.x ORM models and Alembic migrations. The development file is `data/database/disaster_response.db`; tests always create a temporary SQLite file. `database/config/database.py` enables `PRAGMA foreign_keys=ON` for every SQLite connection.

## Entities

- **Districts**: administrative districts, unique by name.
- **Incidents**: reported disasters owned by a district.
- **Resources**: district-level emergency inventory. Supported types include Rescue Teams, Ambulances, Boats, and Medical Units.
- **Resource Allocations**: a quantity of a resource assigned to an incident.
- **Backup Resource Requests**: requests for inventory from a different providing district. Statuses include Pending, Approved, Rejected, Dispatched, Completed, and Cancelled.

## Constraints

- Every entity has an integer primary key named `id`.
- Required business fields are `NOT NULL`; district names are `UNIQUE`.
- All foreign keys are enforced and use `ON DELETE RESTRICT`.
- Resource quantities are non-negative and available quantity cannot exceed total quantity.
- Allocation quantities and requested quantities are positive.
- Approved backup quantity is between zero and requested quantity.
- Requesting and providing districts must differ.
- Timestamps use SQLAlchemy `DateTime(timezone=True)` and SQLite `CURRENT_TIMESTAMP` defaults.

## ER Diagram

```mermaid
erDiagram
    DISTRICTS ||--o{ INCIDENTS : contains
    DISTRICTS ||--o{ RESOURCES : owns
    INCIDENTS ||--o{ RESOURCE_ALLOCATIONS : receives
    RESOURCES ||--o{ RESOURCE_ALLOCATIONS : assigned
    INCIDENTS ||--o{ BACKUP_RESOURCE_REQUESTS : requires
    RESOURCES ||--o{ BACKUP_RESOURCE_REQUESTS : requests
    DISTRICTS ||--o{ BACKUP_RESOURCE_REQUESTS : requests_from
    DISTRICTS ||--o{ BACKUP_RESOURCE_REQUESTS : provides
```

The complete column-level SQL is in `database/schema/tables.sql`; relationship notes are in `database/schema/relationships.md`.
