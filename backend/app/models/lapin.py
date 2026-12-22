import uuid
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class Lapin(Base):
    """Fiche individuelle d'un lapin rattachée à un élevage (multi-tenant)."""

    __tablename__ = "lapin"
    __table_args__ = (
        UniqueConstraint("elevage_id", "code", name="uq_lapin_elevage_code"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    elevage_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("elevage.id", ondelete="CASCADE"), index=True
    )
    code: Mapped[str] = mapped_column(String(50))
    nom: Mapped[str | None] = mapped_column(String(100), nullable=True)
    sexe: Mapped[str] = mapped_column(String(10))
    race: Mapped[str | None] = mapped_column(String(100), nullable=True)
    couleur: Mapped[str | None] = mapped_column(String(100), nullable=True)
    date_naissance: Mapped[date | None] = mapped_column(Date, nullable=True)
    mere_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("lapin.id", ondelete="SET NULL"), nullable=True, index=True
    )
    pere_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("lapin.id", ondelete="SET NULL"), nullable=True, index=True
    )
    portee_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("portee.id", ondelete="SET NULL"), nullable=True, index=True
    )
    statut: Mapped[str] = mapped_column(String(20))
    photo_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    actif: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
