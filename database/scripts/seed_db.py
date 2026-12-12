"""Insert the small, repeatable development dataset."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.config.database import DEFAULT_DATABASE_PATH, create_sqlite_engine
from database.scripts.init_db import initialize_database
from database.models import Base, District, Resource
from sqlalchemy import select
from sqlalchemy.orm import Session

DISTRICTS = [
    ("Colombo", "Western"),
    ("Gampaha", "Western"),
    ("Kalutara", "Western"),
    ("Kegalle", "Sabaragamuwa"),
    ("Ratnapura", "Sabaragamuwa"),
]

RESOURCES = [
    ("Colombo Rescue Team 1", "Rescue Teams", "Colombo", 4),
    ("Gampaha Ambulance Unit", "Ambulances", "Gampaha", 6),
    ("Kalutara River Boats", "Boats", "Kalutara", 3),
    ("Ratnapura Medical Unit", "Medical Units", "Ratnapura", 2),
]


def seed_database(database_path: Path = DEFAULT_DATABASE_PATH) -> None:
    database_path = initialize_database(database_path)
    engine = create_sqlite_engine(f"sqlite:///{database_path.as_posix()}")
    with Session(engine) as session:
        districts = {}
        for name, province in DISTRICTS:
            district = session.scalar(select(District).where(District.name == name))
            if district is None:
                district = District(name=name, province=province)
                session.add(district)
                session.flush()
            districts[name] = district

        for name, resource_type, district_name, quantity in RESOURCES:
            exists = session.scalar(select(Resource).where(Resource.name == name, Resource.district_id == districts[district_name].id))
            if exists is None:
                session.add(Resource(name=name, resource_type=resource_type, district=districts[district_name], total_quantity=quantity, available_quantity=quantity, status="Available"))
        session.commit()
    engine.dispose()


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed development districts and resources")
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE_PATH)
    args = parser.parse_args()
    try:
        seed_database(args.database)
        print(f"Sample data seeded successfully: {args.database}")
        return 0
    except Exception as exc:
        print(f"Sample data seeding failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
