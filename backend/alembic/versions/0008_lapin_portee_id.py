"""ajout portee_id sur lapin

Revision ID: 0008
Revises: 0007
"""
import sqlalchemy as sa

from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("lapin", sa.Column("portee_id", sa.Uuid(), nullable=True))
    op.create_index(op.f("ix_lapin_portee_id"), "lapin", ["portee_id"])
    op.create_foreign_key(
        "fk_lapin_portee_id",
        "lapin",
        "portee",
        ["portee_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint("fk_lapin_portee_id", "lapin", type_="foreignkey")
    op.drop_index(op.f("ix_lapin_portee_id"), table_name="lapin")
    op.drop_column("lapin", "portee_id")
