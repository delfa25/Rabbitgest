"""table lapin

Revision ID: 0003
Revises: 0002
"""
import sqlalchemy as sa

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "lapin",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("elevage_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("nom", sa.String(length=100), nullable=True),
        sa.Column("sexe", sa.String(length=10), nullable=False),
        sa.Column("race", sa.String(length=100), nullable=True),
        sa.Column("couleur", sa.String(length=100), nullable=True),
        sa.Column("date_naissance", sa.Date(), nullable=True),
        sa.Column("mere_id", sa.Uuid(), nullable=True),
        sa.Column("pere_id", sa.Uuid(), nullable=True),
        sa.Column("statut", sa.String(length=20), nullable=False),
        sa.Column("photo_path", sa.String(length=255), nullable=True),
        sa.Column("actif", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["elevage_id"], ["elevage.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["mere_id"], ["lapin.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["pere_id"], ["lapin.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("elevage_id", "code", name="uq_lapin_elevage_code"),
    )
    op.create_index(op.f("ix_lapin_elevage_id"), "lapin", ["elevage_id"])
    op.create_index(op.f("ix_lapin_mere_id"), "lapin", ["mere_id"])
    op.create_index(op.f("ix_lapin_pere_id"), "lapin", ["pere_id"])


def downgrade() -> None:
    op.drop_index(op.f("ix_lapin_pere_id"), table_name="lapin")
    op.drop_index(op.f("ix_lapin_mere_id"), table_name="lapin")
    op.drop_index(op.f("ix_lapin_elevage_id"), table_name="lapin")
    op.drop_table("lapin")
