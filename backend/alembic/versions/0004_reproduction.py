"""tables saillie, palpation, mise_bas, portee

Revision ID: 0004
Revises: 0003
"""
import sqlalchemy as sa

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "saillie",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("elevage_id", sa.Uuid(), nullable=False),
        sa.Column("femelle_id", sa.Uuid(), nullable=False),
        sa.Column("male_id", sa.Uuid(), nullable=False),
        sa.Column("date_saillie", sa.Date(), nullable=False),
        sa.Column("mise_bas_estimee", sa.Date(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["elevage_id"], ["elevage.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["femelle_id"], ["lapin.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["male_id"], ["lapin.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_saillie_elevage_id"), "saillie", ["elevage_id"])
    op.create_index(op.f("ix_saillie_femelle_id"), "saillie", ["femelle_id"])
    op.create_index(op.f("ix_saillie_male_id"), "saillie", ["male_id"])

    op.create_table(
        "palpation",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("elevage_id", sa.Uuid(), nullable=False),
        sa.Column("saillie_id", sa.Uuid(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("positive", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["elevage_id"], ["elevage.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["saillie_id"], ["saillie.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_palpation_elevage_id"), "palpation", ["elevage_id"])
    op.create_index(op.f("ix_palpation_saillie_id"), "palpation", ["saillie_id"], unique=True)

    op.create_table(
        "mise_bas",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("elevage_id", sa.Uuid(), nullable=False),
        sa.Column("saillie_id", sa.Uuid(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("nes", sa.Integer(), nullable=False),
        sa.Column("morts", sa.Integer(), nullable=False),
        sa.Column("males", sa.Integer(), nullable=False),
        sa.Column("femelles", sa.Integer(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["elevage_id"], ["elevage.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["saillie_id"], ["saillie.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_mise_bas_elevage_id"), "mise_bas", ["elevage_id"])
    op.create_index(op.f("ix_mise_bas_saillie_id"), "mise_bas", ["saillie_id"], unique=True)

    op.create_table(
        "portee",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("elevage_id", sa.Uuid(), nullable=False),
        sa.Column("mise_bas_id", sa.Uuid(), nullable=False),
        sa.Column("date_sevrage", sa.Date(), nullable=False),
        sa.Column("date_vente_prevue", sa.Date(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["elevage_id"], ["elevage.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["mise_bas_id"], ["mise_bas.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_portee_elevage_id"), "portee", ["elevage_id"])
    op.create_index(op.f("ix_portee_mise_bas_id"), "portee", ["mise_bas_id"], unique=True)


def downgrade() -> None:
    op.drop_index(op.f("ix_portee_mise_bas_id"), table_name="portee")
    op.drop_index(op.f("ix_portee_elevage_id"), table_name="portee")
    op.drop_table("portee")

    op.drop_index(op.f("ix_mise_bas_saillie_id"), table_name="mise_bas")
    op.drop_index(op.f("ix_mise_bas_elevage_id"), table_name="mise_bas")
    op.drop_table("mise_bas")

    op.drop_index(op.f("ix_palpation_saillie_id"), table_name="palpation")
    op.drop_index(op.f("ix_palpation_elevage_id"), table_name="palpation")
    op.drop_table("palpation")

    op.drop_index(op.f("ix_saillie_male_id"), table_name="saillie")
    op.drop_index(op.f("ix_saillie_femelle_id"), table_name="saillie")
    op.drop_index(op.f("ix_saillie_elevage_id"), table_name="saillie")
    op.drop_table("saillie")
