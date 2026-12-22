import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Depense


def list_depenses(
    db: Session, elevage_id: uuid.UUID, *, type_depense: str | None = None
) -> list[Depense]:
    stmt = select(Depense).where(Depense.elevage_id == elevage_id)
    if type_depense is not None:
        stmt = stmt.where(Depense.type == type_depense)
    return list(
        db.scalars(stmt.order_by(Depense.date.desc(), Depense.created_at.desc()))
    )


def get_depense_by_id(
    db: Session, depense_id: uuid.UUID, elevage_id: uuid.UUID
) -> Depense | None:
    return db.scalar(
        select(Depense).where(Depense.id == depense_id, Depense.elevage_id == elevage_id)
    )


def create_depense(db: Session, depense: Depense) -> Depense:
    db.add(depense)
    db.flush()
    return depense


def delete_depense(db: Session, depense: Depense) -> None:
    db.delete(depense)
