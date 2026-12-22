"""table depense

Revision ID: 0006
Revises: 0005
"""
import sqlalchemy as sa

from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "depense",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("elevage_id", sa.Uuid(), nullable=False),
        sa.Column("libelle", sa.String(length=150), nullable=False),
        sa.Column("type", sa.String(length=32), nullable=False),
        sa.Column("montant", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["elevage_id"], ["elevage.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_depense_date"), "depense", ["date"])
    op.create_index(op.f("ix_depense_elevage_id"), "depense", ["elevage_id"])
    op.create_index(op.f("ix_depense_type"), "depense", ["type"])


def downgrade() -> None:
    op.drop_index(op.f("ix_depense_type"), table_name="depense")
    op.drop_index(op.f("ix_depense_elevage_id"), table_name="depense")
    op.drop_index(op.f("ix_depense_date"), table_name="depense")
    op.drop_table("depense")
