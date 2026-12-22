import uuid

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import Lapin


def list_lapins(
    db: Session,
    elevage_id: uuid.UUID,
    *,
    sexe: str | None = None,
    statut: str | None = None,
    actif: bool | None = None,
    search: str | None = None,
) -> list[Lapin]:
    stmt = select(Lapin).where(Lapin.elevage_id == elevage_id)
    if sexe is not None:
        stmt = stmt.where(Lapin.sexe == sexe)
    if statut is not None:
        stmt = stmt.where(Lapin.statut == statut)
    if actif is not None:
        stmt = stmt.where(Lapin.actif == actif)
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Lapin.code.ilike(pattern),
                Lapin.nom.ilike(pattern),
                Lapin.race.ilike(pattern),
                Lapin.couleur.ilike(pattern),
            )
        )
    return list(db.scalars(stmt.order_by(Lapin.code, Lapin.created_at)))


def get_lapin_by_id(
    db: Session, lapin_id: uuid.UUID, elevage_id: uuid.UUID
) -> Lapin | None:
    return db.scalar(
        select(Lapin).where(Lapin.id == lapin_id, Lapin.elevage_id == elevage_id)
    )


def get_lapin_by_code(
    db: Session, code: str, elevage_id: uuid.UUID
) -> Lapin | None:
    return db.scalar(
        select(Lapin).where(Lapin.code == code, Lapin.elevage_id == elevage_id)
    )


def list_descendants(
    db: Session, lapin_id: uuid.UUID, elevage_id: uuid.UUID
) -> list[Lapin]:
    return list(
        db.scalars(
            select(Lapin)
            .where(
                Lapin.elevage_id == elevage_id,
                or_(Lapin.mere_id == lapin_id, Lapin.pere_id == lapin_id),
            )
            .order_by(Lapin.date_naissance, Lapin.code)
        )
    )


def list_lapins_for_portee(
    db: Session, portee_id: uuid.UUID, elevage_id: uuid.UUID
) -> list[Lapin]:
    return list(
        db.scalars(
            select(Lapin)
            .where(Lapin.elevage_id == elevage_id, Lapin.portee_id == portee_id)
            .order_by(Lapin.code, Lapin.created_at)
        )
    )


def list_lapins_with_portee(db: Session, elevage_id: uuid.UUID) -> list[Lapin]:
    return list(
        db.scalars(
            select(Lapin)
            .where(Lapin.elevage_id == elevage_id, Lapin.portee_id.is_not(None))
            .order_by(Lapin.code, Lapin.created_at)
        )
    )


def create_lapin(db: Session, lapin: Lapin) -> Lapin:
    db.add(lapin)
    db.flush()
    return lapin


def delete_lapin(db: Session, lapin: Lapin) -> None:
    db.delete(lapin)
