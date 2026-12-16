"""Optional original journal reference. Keep dangling references for R012."""

from alembic import op
import sqlalchemy as sa

revision = "110_links"
down_revision = "0c01a95fd215"


def upgrade():
    op.add_column("entries", sa.Column("reverses", sa.String()))


def downgrade():
    op.drop_column("entries", "reverses")
