import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class Parametre(Base):
    """Surcharge d'un des 10 commandements pour un élevage donné."""

    __tablename__ = "parametre"
    __table_args__ = (
        UniqueConstraint("elevage_id", "cle", name="uq_parametre_elevage_cle"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    elevage_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("elevage.id", ondelete="CASCADE"), index=True
    )
    cle: Mapped[str] = mapped_column(String(64))
    valeur: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
