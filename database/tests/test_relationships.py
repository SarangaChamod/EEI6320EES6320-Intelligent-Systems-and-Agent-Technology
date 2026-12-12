from datetime import datetime, timezone

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from database.models import BackupResourceRequest, ResourceAllocation


def test_relationships_round_trip(session, base_records):
    district, other, incident, resource = base_records
    allocation = ResourceAllocation(incident=incident, resource=resource, quantity=2, allocation_status="Allocated", allocated_at=datetime.now(timezone.utc))
    request = BackupResourceRequest(incident=incident, requesting_district=district, providing_district=other, resource=resource, requested_quantity=4, approved_quantity=3, request_status="Pending", requested_at=datetime.now(timezone.utc))
    session.add_all([allocation, request])
    session.commit()
    session.refresh(incident)
    assert incident.allocations[0].resource is resource
    assert incident.backup_requests[0].providing_district is other


@pytest.mark.parametrize("quantity", [0, -1])
def test_allocation_quantity_must_be_positive(session, base_records, quantity):
    _, _, incident, resource = base_records
    session.add(ResourceAllocation(incident=incident, resource=resource, quantity=quantity, allocation_status="Allocated", allocated_at=datetime.now(timezone.utc)))
    with pytest.raises(IntegrityError):
        session.commit()


def test_backup_request_constraints(session, base_records):
    district, other, incident, resource = base_records
    session.add(BackupResourceRequest(incident=incident, requesting_district=district, providing_district=district, resource=resource, requested_quantity=4, approved_quantity=0, request_status="Pending", requested_at=datetime.now(timezone.utc)))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()
    session.add(BackupResourceRequest(incident=incident, requesting_district=district, providing_district=other, resource=resource, requested_quantity=4, approved_quantity=5, request_status="Pending", requested_at=datetime.now(timezone.utc)))
    with pytest.raises(IntegrityError):
        session.commit()


def test_invalid_foreign_keys_are_rejected(session, base_records):
    with pytest.raises(IntegrityError):
        session.execute(text("INSERT INTO incidents (title, disaster_type, district_id, location, affected_population, severity, risk_score, priority_level, status, reported_at) VALUES ('bad', 'Flood', 9999, 'x', 0, 'Low', 0, 'Low', 'Open', CURRENT_TIMESTAMP)"))
        session.commit()
