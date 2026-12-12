from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from database.models import Base, District, Incident, Resource


@pytest.fixture()
def session(tmp_path):
    engine = create_engine(f"sqlite:///{(tmp_path / 'test.db').as_posix()}", future=True)

    @event.listens_for(engine, "connect")
    def _foreign_keys(dbapi_connection, _record):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    with Session(engine) as db:
        yield db
    engine.dispose()


@pytest.fixture()
def base_records(session):
    district = District(name="Test District", province="Test Province")
    other = District(name="Other District", province="Test Province")
    session.add_all([district, other])
    session.flush()
    incident = Incident(title="Flood", description="Test", disaster_type="Flood", district=district, location="Test", affected_population=10, severity="High", risk_score=70, priority_level="High", status="Open", reported_at=datetime.now(timezone.utc))
    resource = Resource(name="Test Ambulances", resource_type="Ambulances", district=district, total_quantity=10, available_quantity=10, status="Available")
    session.add_all([incident, resource])
    session.commit()
    return district, other, incident, resource
