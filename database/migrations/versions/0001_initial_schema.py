"""Create the original schema from a frozen snapshot, never current ORM metadata."""

from alembic import op
import sqlalchemy as sa

revision = "0001_initial_schema"
down_revision = None
branch_labels = None

# Deliberately frozen at revision 0001 (before the incident counters). Existing
# unversioned installations are adopted without dropping or replacing tables.
SCHEMA = """
CREATE TABLE IF NOT EXISTS districts (
    id INTEGER PRIMARY KEY, name VARCHAR(100) NOT NULL UNIQUE,
    province VARCHAR(100) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS incidents (
    id INTEGER PRIMARY KEY, title VARCHAR(200) NOT NULL, description TEXT,
    disaster_type VARCHAR(50) NOT NULL,
    district_id INTEGER NOT NULL REFERENCES districts(id) ON DELETE RESTRICT,
    location VARCHAR(255) NOT NULL,
    affected_population INTEGER NOT NULL CHECK (affected_population >= 0),
    severity VARCHAR(20) NOT NULL,
    risk_score NUMERIC(5,2) NOT NULL CHECK (risk_score >= 0 AND risk_score <= 100),
    priority_level VARCHAR(20) NOT NULL, status VARCHAR(20) NOT NULL,
    reported_at DATETIME NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS resources (
    id INTEGER PRIMARY KEY, name VARCHAR(150) NOT NULL, resource_type VARCHAR(50) NOT NULL,
    district_id INTEGER NOT NULL REFERENCES districts(id) ON DELETE RESTRICT,
    total_quantity INTEGER NOT NULL CHECK (total_quantity >= 0),
    available_quantity INTEGER NOT NULL CHECK (available_quantity >= 0 AND available_quantity <= total_quantity),
    status VARCHAR(20) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS resource_allocations (
    id INTEGER PRIMARY KEY,
    incident_id INTEGER NOT NULL REFERENCES incidents(id) ON DELETE RESTRICT,
    resource_id INTEGER NOT NULL REFERENCES resources(id) ON DELETE RESTRICT,
    quantity INTEGER NOT NULL CHECK (quantity > 0), allocation_status VARCHAR(20) NOT NULL,
    allocated_at DATETIME NOT NULL, dispatched_at DATETIME, completed_at DATETIME,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS backup_resource_requests (
    id INTEGER PRIMARY KEY,
    incident_id INTEGER NOT NULL REFERENCES incidents(id) ON DELETE RESTRICT,
    requesting_district_id INTEGER NOT NULL REFERENCES districts(id) ON DELETE RESTRICT,
    providing_district_id INTEGER NOT NULL REFERENCES districts(id) ON DELETE RESTRICT,
    resource_id INTEGER NOT NULL REFERENCES resources(id) ON DELETE RESTRICT,
    requested_quantity INTEGER NOT NULL CHECK (requested_quantity > 0),
    approved_quantity INTEGER NOT NULL CHECK (approved_quantity >= 0 AND approved_quantity <= requested_quantity),
    request_status VARCHAR(20) NOT NULL, requested_at DATETIME NOT NULL,
    approved_at DATETIME, dispatched_at DATETIME,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (requesting_district_id <> providing_district_id)
);
CREATE INDEX IF NOT EXISTS ix_incidents_district_id ON incidents (district_id);
CREATE INDEX IF NOT EXISTS ix_resources_district_id ON resources (district_id);
CREATE INDEX IF NOT EXISTS ix_resource_allocations_incident_id ON resource_allocations (incident_id);
CREATE INDEX IF NOT EXISTS ix_resource_allocations_resource_id ON resource_allocations (resource_id);
CREATE INDEX IF NOT EXISTS ix_backup_resource_requests_incident_id ON backup_resource_requests (incident_id);
CREATE INDEX IF NOT EXISTS ix_backup_resource_requests_requesting_district_id ON backup_resource_requests (requesting_district_id);
CREATE INDEX IF NOT EXISTS ix_backup_resource_requests_providing_district_id ON backup_resource_requests (providing_district_id);
CREATE INDEX IF NOT EXISTS ix_backup_resource_requests_resource_id ON backup_resource_requests (resource_id);
"""


def upgrade() -> None:
    for statement in SCHEMA.split(";"):
        if statement.strip():
            op.execute(sa.text(statement))


def downgrade() -> None:
    for table in ("backup_resource_requests", "resource_allocations", "resources", "incidents", "districts"):
        op.drop_table(table)
