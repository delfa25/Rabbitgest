"""totp sur utilisateur et table audit_log

Revision ID: 0007
Revises: 0006
"""
import sqlalchemy as sa

from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "utilisateur",
        sa.Column("totp_enabled", sa.Boolean(), server_default=sa.false(), nullable=False),
    )
    op.add_column(
        "utilisateur",
        sa.Column("totp_secret_encrypted", sa.String(length=255), nullable=True),
    )

    op.create_table(
        "audit_log",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("elevage_id", sa.Uuid(), nullable=True),
        sa.Column("utilisateur_id", sa.Uuid(), nullable=True),
        sa.Column("actor_email", sa.String(length=254), nullable=True),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("cible_type", sa.String(length=64), nullable=True),
        sa.Column("cible_id", sa.String(length=64), nullable=True),
        sa.Column("details", sa.Text(), nullable=True),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["elevage_id"], ["elevage.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["utilisateur_id"], ["utilisateur.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_audit_log_action"), "audit_log", ["action"])
    op.create_index(op.f("ix_audit_log_created_at"), "audit_log", ["created_at"])
    op.create_index(op.f("ix_audit_log_elevage_id"), "audit_log", ["elevage_id"])
    op.create_index(op.f("ix_audit_log_utilisateur_id"), "audit_log", ["utilisateur_id"])


def downgrade() -> None:
    op.drop_index(op.f("ix_audit_log_utilisateur_id"), table_name="audit_log")
    op.drop_index(op.f("ix_audit_log_elevage_id"), table_name="audit_log")
    op.drop_index(op.f("ix_audit_log_created_at"), table_name="audit_log")
    op.drop_index(op.f("ix_audit_log_action"), table_name="audit_log")
    op.drop_table("audit_log")

    op.drop_column("utilisateur", "totp_secret_encrypted")
    op.drop_column("utilisateur", "totp_enabled")
