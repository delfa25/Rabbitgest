"""engraissement, ventes, parametres et suivi sevrage/mortalite sur portee

Revision ID: 0005
Revises: 0004
"""
import sqlalchemy as sa

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("portee", sa.Column("sevrage_effectif_date", sa.Date(), nullable=True))
    op.add_column("portee", sa.Column("effectif_sevre", sa.Integer(), nullable=True))
    op.add_column(
        "portee",
        sa.Column("morts_maternite", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "portee",
        sa.Column("morts_engraissement", sa.Integer(), server_default="0", nullable=False),
    )

    op.create_table(
        "pesee",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("elevage_id", sa.Uuid(), nullable=False),
        sa.Column("portee_id", sa.Uuid(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("poids_moyen_g", sa.Integer(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["elevage_id"], ["elevage.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["portee_id"], ["portee.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_pesee_elevage_id"), "pesee", ["elevage_id"])
    op.create_index(op.f("ix_pesee_portee_id"), "pesee", ["portee_id"])

    op.create_table(
        "vente",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("elevage_id", sa.Uuid(), nullable=False),
        sa.Column("portee_id", sa.Uuid(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("quantite", sa.Integer(), nullable=False),
        sa.Column("prix", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["elevage_id"], ["elevage.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["portee_id"], ["portee.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_vente_elevage_id"), "vente", ["elevage_id"])
    op.create_index(op.f("ix_vente_portee_id"), "vente", ["portee_id"])

    op.create_table(
        "parametre",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("elevage_id", sa.Uuid(), nullable=False),
        sa.Column("cle", sa.String(length=64), nullable=False),
        sa.Column("valeur", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["elevage_id"], ["elevage.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("elevage_id", "cle", name="uq_parametre_elevage_cle"),
    )
    op.create_index(op.f("ix_parametre_elevage_id"), "parametre", ["elevage_id"])


def downgrade() -> None:
    op.drop_index(op.f("ix_parametre_elevage_id"), table_name="parametre")
    op.drop_table("parametre")

    op.drop_index(op.f("ix_vente_portee_id"), table_name="vente")
    op.drop_index(op.f("ix_vente_elevage_id"), table_name="vente")
    op.drop_table("vente")

    op.drop_index(op.f("ix_pesee_portee_id"), table_name="pesee")
    op.drop_index(op.f("ix_pesee_elevage_id"), table_name="pesee")
    op.drop_table("pesee")

    op.drop_column("portee", "morts_engraissement")
    op.drop_column("portee", "morts_maternite")
    op.drop_column("portee", "effectif_sevre")
    op.drop_column("portee", "sevrage_effectif_date")
