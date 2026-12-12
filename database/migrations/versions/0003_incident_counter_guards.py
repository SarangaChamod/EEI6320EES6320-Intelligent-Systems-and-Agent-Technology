"""Enforce counter invariants on existing SQLite tables without rebuilding parents.

Triggers preserve IDs, related rows and existing values. Fresh ORM tables also have
CHECK constraints; legacy tables receive equivalent write protection here.
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_incident_counter_guards"
down_revision = "0002_incident_management_fields"
branch_labels = None


def upgrade() -> None:
    invalid = op.get_bind().execute(sa.text(
        "SELECT count(*) FROM incidents WHERE medical_needs IS NULL OR medical_needs < 0 "
        "OR vulnerable_people IS NULL OR vulnerable_people < 0"
    )).scalar_one()
    if invalid:
        raise RuntimeError("Existing incident counters violate constraints; no records were changed. Review invalid rows before retrying migration.")
    for action in ("INSERT", "UPDATE"):
        op.execute(sa.text(f"""
            CREATE TRIGGER IF NOT EXISTS ck_incidents_counters_{action.lower()}
            BEFORE {action} ON incidents
            WHEN NEW.medical_needs IS NULL OR NEW.medical_needs < 0
              OR NEW.vulnerable_people IS NULL OR NEW.vulnerable_people < 0
            BEGIN
                SELECT RAISE(ABORT, 'Incident counters must be nonnegative');
            END
        """))


def downgrade() -> None:
    for action in ("insert", "update"):
        op.execute(sa.text(f"DROP TRIGGER IF EXISTS ck_incidents_counters_{action}"))
