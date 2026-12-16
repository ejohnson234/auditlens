"""Engagement identities, sessions and activity."""

from alembic import op
import sqlalchemy as sa

revision = "111_access"
down_revision = "110_links"


def upgrade():
    op.add_column("reviews", sa.Column("details", sa.JSON()))
    op.create_table(
        "members",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "engagement",
            sa.Integer,
            sa.ForeignKey("engagements.id"),
            nullable=False,
            index=True,
        ),
        sa.Column("username", sa.String, nullable=False),
        sa.Column("password_hash", sa.String, nullable=False),
        sa.Column("role", sa.String, nullable=False),
        sa.UniqueConstraint("engagement", "username"),
    )
    op.create_table(
        "sessions",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "member",
            sa.Integer,
            sa.ForeignKey("members.id"),
            nullable=False,
            index=True,
        ),
        sa.Column("digest", sa.String, unique=True, nullable=False),
        sa.Column("expires", sa.BigInteger, nullable=False),
    )
    op.create_table(
        "activity",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "engagement",
            sa.Integer,
            sa.ForeignKey("engagements.id"),
            nullable=False,
            index=True,
        ),
        sa.Column("created", sa.DateTime, server_default=sa.func.now(), nullable=False),
        *[
            sa.Column(k, sa.String, nullable=False)
            for k in ("organization", "actor", "action", "resource")
        ],
    )


def downgrade():
    for table in ("activity", "sessions", "members"):
        op.drop_table(table)
    op.drop_column("reviews", "details")
