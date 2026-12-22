import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class ModuleApp(StrEnum):
    """Modules fonctionnels de l'application pouvant être attribués aux employés."""

    LAPINS = "lapins"
    REPRODUCTION = "reproduction"
    ENGRAISSEMENT = "engraissement"
    VENTES = "ventes"
    DEPENSES = "depenses"
    PARAMETRES = "parametres"
    EMPLOYES = "employes"


class NiveauAcces(StrEnum):
    """Niveau de droit sur un module."""

    AUCUN = "aucun"
    LECTURE = "lecture"
    ECRITURE = "ecriture"


class UtilisateurPermission(Base):
    """Droit attribué par l'administrateur à un employé sur un module donné."""

    __tablename__ = "utilisateur_permission"
    __table_args__ = (
        UniqueConstraint("utilisateur_id", "module", name="uq_utilisateur_permission_module"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    elevage_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("elevage.id", ondelete="CASCADE"), index=True
    )
    utilisateur_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("utilisateur.id", ondelete="CASCADE"), index=True
    )
    module: Mapped[str] = mapped_column(String(32))
    niveau: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
