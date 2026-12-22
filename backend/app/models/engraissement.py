import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class Pesee(Base):
    """Pesée périodique d'une portée en engraissement (poids moyen en grammes)."""

    __tablename__ = "pesee"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    elevage_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("elevage.id", ondelete="CASCADE"), index=True
    )
    portee_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("portee.id", ondelete="CASCADE"), index=True
    )
    date: Mapped[date] = mapped_column(Date)
    poids_moyen_g: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Vente(Base):
    """Vente de lapins issue d'une portée (autorisée à partir de 10 semaines)."""

    __tablename__ = "vente"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    elevage_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("elevage.id", ondelete="CASCADE"), index=True
    )
    portee_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("portee.id", ondelete="CASCADE"), index=True
    )
    date: Mapped[date] = mapped_column(Date)
    quantite: Mapped[int] = mapped_column(Integer)
    prix: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
