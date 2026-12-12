from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError
import pytest

from database.models import District, Resource


def test_all_tables_and_primary_keys(session):
    names = set(inspect(session.bind).get_table_names())
    assert {"districts", "incidents", "resources", "resource_allocations", "backup_resource_requests"} <= names
    for table in names & {"districts", "incidents", "resources", "resource_allocations", "backup_resource_requests"}:
        assert inspect(session.bind).get_pk_constraint(table)["constrained_columns"] == ["id"]


def test_foreign_keys_are_enabled(session):
    assert session.scalar(text("PRAGMA foreign_keys")) == 1


def test_district_names_are_unique(session):
    session.add(District(name="Test District", province="Existing"))
    session.flush()
    session.add(District(name="Test District", province="Duplicate"))
    with pytest.raises(IntegrityError):
        session.commit()


@pytest.mark.parametrize("total,available", [(-1, 0), (5, -1), (5, 6)])
def test_resource_quantities_are_constrained(session, total, available):
    session.add(Resource(name="Invalid", resource_type="Boats", district_id=1, total_quantity=total, available_quantity=available, status="Available"))
    with pytest.raises(IntegrityError):
        session.commit()
