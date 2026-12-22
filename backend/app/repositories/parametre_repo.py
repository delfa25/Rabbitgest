import uuid

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import Parametre


def list_parametres(db: Session, elevage_id: uuid.UUID) -> list[Parametre]:
    return list(
        db.scalars(select(Parametre).where(Parametre.elevage_id == elevage_id))
    )


def upsert_parametres(
    db: Session, elevage_id: uuid.UUID, updates: dict[str, str]
) -> None:
    existing = {p.cle: p for p in list_parametres(db, elevage_id)}
    for cle, valeur in updates.items():
        if cle in existing:
            existing[cle].valeur = valeur
        else:
            db.add(Parametre(elevage_id=elevage_id, cle=cle, valeur=valeur))


def reset_parametres(db: Session, elevage_id: uuid.UUID) -> None:
    db.execute(delete(Parametre).where(Parametre.elevage_id == elevage_id))
