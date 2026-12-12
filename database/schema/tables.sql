PRAGMA foreign_keys = ON;

CREATE TABLE districts (
    id INTEGER PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    province VARCHAR(100) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE incidents (
    id INTEGER PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    disaster_type VARCHAR(50) NOT NULL,
    district_id INTEGER NOT NULL REFERENCES districts(id) ON DELETE RESTRICT,
    location VARCHAR(255) NOT NULL,
    affected_population INTEGER NOT NULL CHECK (affected_population >= 0),
    medical_needs INTEGER NOT NULL DEFAULT 0 CHECK (medical_needs >= 0),
    vulnerable_people INTEGER NOT NULL DEFAULT 0 CHECK (vulnerable_people >= 0),
    severity VARCHAR(20) NOT NULL,
    risk_score NUMERIC(5, 2) NOT NULL CHECK (risk_score >= 0 AND risk_score <= 100),
    priority_level VARCHAR(20) NOT NULL,
    status VARCHAR(20) NOT NULL,
    reported_at DATETIME NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE resources (
    id INTEGER PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    resource_type VARCHAR(50) NOT NULL,
    district_id INTEGER NOT NULL REFERENCES districts(id) ON DELETE RESTRICT,
    total_quantity INTEGER NOT NULL CHECK (total_quantity >= 0),
    available_quantity INTEGER NOT NULL CHECK (available_quantity >= 0 AND available_quantity <= total_quantity),
    status VARCHAR(20) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE resource_allocations (
    id INTEGER PRIMARY KEY,
    incident_id INTEGER NOT NULL REFERENCES incidents(id) ON DELETE RESTRICT,
    resource_id INTEGER NOT NULL REFERENCES resources(id) ON DELETE RESTRICT,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    allocation_status VARCHAR(20) NOT NULL,
    allocated_at DATETIME NOT NULL,
    dispatched_at DATETIME,
    completed_at DATETIME,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE backup_resource_requests (
    id INTEGER PRIMARY KEY,
    incident_id INTEGER NOT NULL REFERENCES incidents(id) ON DELETE RESTRICT,
    requesting_district_id INTEGER NOT NULL REFERENCES districts(id) ON DELETE RESTRICT,
    providing_district_id INTEGER NOT NULL REFERENCES districts(id) ON DELETE RESTRICT,
    resource_id INTEGER NOT NULL REFERENCES resources(id) ON DELETE RESTRICT,
    requested_quantity INTEGER NOT NULL CHECK (requested_quantity > 0),
    approved_quantity INTEGER NOT NULL CHECK (approved_quantity >= 0 AND approved_quantity <= requested_quantity),
    request_status VARCHAR(20) NOT NULL,
    requested_at DATETIME NOT NULL,
    approved_at DATETIME,
    dispatched_at DATETIME,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (requesting_district_id <> providing_district_id)
);

CREATE INDEX ix_incidents_district_id ON incidents (district_id);
CREATE INDEX ix_resources_district_id ON resources (district_id);
CREATE INDEX ix_resource_allocations_incident_id ON resource_allocations (incident_id);
CREATE INDEX ix_resource_allocations_resource_id ON resource_allocations (resource_id);
CREATE INDEX ix_backup_requests_incident_id ON backup_resource_requests (incident_id);
CREATE INDEX ix_backup_requests_requesting_district_id ON backup_resource_requests (requesting_district_id);
CREATE INDEX ix_backup_requests_providing_district_id ON backup_resource_requests (providing_district_id);
CREATE INDEX ix_backup_requests_resource_id ON backup_resource_requests (resource_id);
