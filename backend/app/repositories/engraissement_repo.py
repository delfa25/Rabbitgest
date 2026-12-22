import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import MiseBas, Pesee, Portee, Saillie, Vente


def get_portee_by_id(
    db: Session, portee_id: uuid.UUID, elevage_id: uuid.UUID
) -> Portee | None:
    return db.scalar(
        select(Portee).where(Portee.id == portee_id, Portee.elevage_id == elevage_id)
    )


def get_mise_bas_by_id(
    db: Session, mise_bas_id: uuid.UUID, elevage_id: uuid.UUID
) -> MiseBas | None:
    return db.scalar(
        select(MiseBas).where(MiseBas.id == mise_bas_id, MiseBas.elevage_id == elevage_id)
    )


def get_saillie_by_id(
    db: Session, saillie_id: uuid.UUID, elevage_id: uuid.UUID
) -> Saillie | None:
    return db.scalar(
        select(Saillie).where(Saillie.id == saillie_id, Saillie.elevage_id == elevage_id)
    )


def list_portees(db: Session, elevage_id: uuid.UUID) -> list[Portee]:
    return list(
        db.scalars(
            select(Portee)
            .where(Portee.elevage_id == elevage_id)
            .order_by(Portee.date_sevrage.desc(), Portee.created_at.desc())
        )
    )


def list_pesees(db: Session, elevage_id: uuid.UUID) -> list[Pesee]:
    return list(
        db.scalars(
            select(Pesee)
            .where(Pesee.elevage_id == elevage_id)
            .order_by(Pesee.date.asc(), Pesee.created_at.asc())
        )
    )


def create_pesee(db: Session, pesee: Pesee) -> Pesee:
    db.add(pesee)
    db.flush()
    return pesee


def get_pesee_by_id(
    db: Session, pesee_id: uuid.UUID, elevage_id: uuid.UUID
) -> Pesee | None:
    return db.scalar(
        select(Pesee).where(Pesee.id == pesee_id, Pesee.elevage_id == elevage_id)
    )


def delete_pesee(db: Session, pesee: Pesee) -> None:
    db.delete(pesee)


def delete_portee(db: Session, portee: Portee) -> None:
    db.delete(portee)


def list_ventes(db: Session, elevage_id: uuid.UUID) -> list[Vente]:
    return list(
        db.scalars(
            select(Vente)
            .where(Vente.elevage_id == elevage_id)
            .order_by(Vente.date.desc(), Vente.created_at.desc())
        )
    )


def list_ventes_for_portee(
    db: Session, portee_id: uuid.UUID, elevage_id: uuid.UUID
) -> list[Vente]:
    return list(
        db.scalars(
            select(Vente).where(Vente.portee_id == portee_id, Vente.elevage_id == elevage_id)
        )
    )


def get_vente_by_id(
    db: Session, vente_id: uuid.UUID, elevage_id: uuid.UUID
) -> Vente | None:
    return db.scalar(
        select(Vente).where(Vente.id == vente_id, Vente.elevage_id == elevage_id)
    )


def create_vente(db: Session, vente: Vente) -> Vente:
    db.add(vente)
    db.flush()
    return vente


def delete_vente(db: Session, vente: Vente) -> None:
    db.delete(vente)
