"""Add incident counters required by Incident Management."""

from alembic import op
import sqlalchemy as sa

revision = "0002_incident_management_fields"
down_revision = "0001_initial_schema"
branch_labels = None


def upgrade() -> None:
    # Older local releases used create_all/startup ALTERs without revision tracking.
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("incidents")}
    for name in ("medical_needs", "vulnerable_people"):
        if name not in columns:
            op.add_column("incidents", sa.Column(name, sa.Integer(), sa.CheckConstraint(f"{name} >= 0"), nullable=False, server_default="0"))


def downgrade() -> None:
    op.drop_column("incidents", "vulnerable_people")
    op.drop_column("incidents", "medical_needs")
