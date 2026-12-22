import uuid
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class Saillie(Base):
    """Accouplement entre une femelle et un mâle d'un même élevage."""

    __tablename__ = "saillie"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    elevage_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("elevage.id", ondelete="CASCADE"), index=True
    )
    femelle_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("lapin.id", ondelete="CASCADE"), index=True
    )
    male_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("lapin.id", ondelete="CASCADE"), index=True
    )
    date_saillie: Mapped[date] = mapped_column(Date)
    mise_bas_estimee: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Palpation(Base):
    """Contrôle de gestation associé à une saillie (0..1)."""

    __tablename__ = "palpation"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    elevage_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("elevage.id", ondelete="CASCADE"), index=True
    )
    saillie_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("saillie.id", ondelete="CASCADE"), unique=True, index=True
    )
    date: Mapped[date] = mapped_column(Date)
    positive: Mapped[bool] = mapped_column(Boolean)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class MiseBas(Base):
    """Naissance issue d'une saillie (0..1)."""

    __tablename__ = "mise_bas"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    elevage_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("elevage.id", ondelete="CASCADE"), index=True
    )
    saillie_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("saillie.id", ondelete="CASCADE"), unique=True, index=True
    )
    date: Mapped[date] = mapped_column(Date)
    nes: Mapped[int] = mapped_column(Integer)
    morts: Mapped[int] = mapped_column(Integer, default=0)
    males: Mapped[int] = mapped_column(Integer, default=0)
    femelles: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Portee(Base):
    """Portée créée automatiquement à la mise bas avec ses dates cibles."""

    __tablename__ = "portee"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    elevage_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("elevage.id", ondelete="CASCADE"), index=True
    )
    mise_bas_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("mise_bas.id", ondelete="CASCADE"), unique=True, index=True
    )
    date_sevrage: Mapped[date] = mapped_column(Date)
    date_vente_prevue: Mapped[date] = mapped_column(Date)
    sevrage_effectif_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    effectif_sevre: Mapped[int | None] = mapped_column(Integer, nullable=True)
    morts_maternite: Mapped[int] = mapped_column(Integer, default=0)
    morts_engraissement: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
