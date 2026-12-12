"""Create the initial disaster response schema."""

from alembic import op
import sqlalchemy as sa

revision = "0001_initial_schema"
down_revision = None
branch_labels = None


def upgrade() -> None:
    from database.models import Base
    bind = op.get_bind()
    Base.metadata.create_all(bind)


def downgrade() -> None:
    from database.models import Base
    bind = op.get_bind()
    Base.metadata.drop_all(bind)
