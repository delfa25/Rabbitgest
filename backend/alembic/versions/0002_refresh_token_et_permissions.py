"""refresh_token et utilisateur_permission

Revision ID: 0002
Revises: 0001
"""
import sqlalchemy as sa

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "refresh_token",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("elevage_id", sa.Uuid(), nullable=False),
        sa.Column("utilisateur_id", sa.Uuid(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["elevage_id"], ["elevage.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["utilisateur_id"], ["utilisateur.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_refresh_token_elevage_id"), "refresh_token", ["elevage_id"])
    op.create_index(
        op.f("ix_refresh_token_token_hash"), "refresh_token", ["token_hash"], unique=True
    )
    op.create_index(op.f("ix_refresh_token_utilisateur_id"), "refresh_token", ["utilisateur_id"])

    op.create_table(
        "utilisateur_permission",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("elevage_id", sa.Uuid(), nullable=False),
        sa.Column("utilisateur_id", sa.Uuid(), nullable=False),
        sa.Column("module", sa.String(length=32), nullable=False),
        sa.Column("niveau", sa.String(length=16), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["elevage_id"], ["elevage.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["utilisateur_id"], ["utilisateur.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("utilisateur_id", "module", name="uq_utilisateur_permission_module"),
    )
    op.create_index(
        op.f("ix_utilisateur_permission_elevage_id"), "utilisateur_permission", ["elevage_id"]
    )
    op.create_index(
        op.f("ix_utilisateur_permission_utilisateur_id"),
        "utilisateur_permission",
        ["utilisateur_id"],
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_utilisateur_permission_utilisateur_id"), table_name="utilisateur_permission"
    )
    op.drop_index(op.f("ix_utilisateur_permission_elevage_id"), table_name="utilisateur_permission")
    op.drop_table("utilisateur_permission")

    op.drop_index(op.f("ix_refresh_token_utilisateur_id"), table_name="refresh_token")
    op.drop_index(op.f("ix_refresh_token_token_hash"), table_name="refresh_token")
    op.drop_index(op.f("ix_refresh_token_elevage_id"), table_name="refresh_token")
    op.drop_table("refresh_token")
