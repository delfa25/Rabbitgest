import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Numeric, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class Depense(Base):
    """Dépense de l'élevage (alimentation, soins, matériel, autre)."""

    __tablename__ = "depense"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    elevage_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("elevage.id", ondelete="CASCADE"), index=True
    )
    libelle: Mapped[str] = mapped_column(String(150))
    type: Mapped[str] = mapped_column(String(32), index=True)
    montant: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    date: Mapped[date] = mapped_column(Date, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
