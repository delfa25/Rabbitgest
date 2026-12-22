import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.lapin import StatutLapin
from app.models import Lapin, MiseBas, Palpation, Portee, Saillie

_STATUTS_HORS_REPRO = (
    StatutLapin.VENDU.value,
    StatutLapin.DECEDE.value,
    StatutLapin.ENGRAISSEMENT.value,
)


def list_saillies(db: Session, elevage_id: uuid.UUID) -> list[Saillie]:
    return list(
        db.scalars(
            select(Saillie)
            .where(Saillie.elevage_id == elevage_id)
            .order_by(Saillie.date_saillie.desc(), Saillie.created_at.desc())
        )
    )


def get_saillie_by_id(
    db: Session, saillie_id: uuid.UUID, elevage_id: uuid.UUID
) -> Saillie | None:
    return db.scalar(
        select(Saillie).where(Saillie.id == saillie_id, Saillie.elevage_id == elevage_id)
    )


def get_palpation_by_saillie(
    db: Session, saillie_id: uuid.UUID, elevage_id: uuid.UUID
) -> Palpation | None:
    return db.scalar(
        select(Palpation).where(
            Palpation.saillie_id == saillie_id, Palpation.elevage_id == elevage_id
        )
    )


def get_mise_bas_by_saillie(
    db: Session, saillie_id: uuid.UUID, elevage_id: uuid.UUID
) -> MiseBas | None:
    return db.scalar(
        select(MiseBas).where(
            MiseBas.saillie_id == saillie_id, MiseBas.elevage_id == elevage_id
        )
    )


def list_palpations_in_elevage(db: Session, elevage_id: uuid.UUID) -> list[Palpation]:
    return list(db.scalars(select(Palpation).where(Palpation.elevage_id == elevage_id)))


def list_mises_bas_in_elevage(db: Session, elevage_id: uuid.UUID) -> list[MiseBas]:
    return list(db.scalars(select(MiseBas).where(MiseBas.elevage_id == elevage_id)))


def list_portees_in_elevage(db: Session, elevage_id: uuid.UUID) -> list[Portee]:
    return list(db.scalars(select(Portee).where(Portee.elevage_id == elevage_id)))


def list_reproducteurs_actifs(db: Session, elevage_id: uuid.UUID) -> list[Lapin]:
    return list(
        db.scalars(
            select(Lapin).where(
                Lapin.elevage_id == elevage_id,
                Lapin.actif.is_(True),
                Lapin.statut.not_in(_STATUTS_HORS_REPRO),
            )
        )
    )


def create_saillie(db: Session, saillie: Saillie) -> Saillie:
    db.add(saillie)
    db.flush()
    return saillie


def delete_saillie(db: Session, saillie: Saillie) -> None:
    db.delete(saillie)


def create_palpation(db: Session, palpation: Palpation) -> Palpation:
    db.add(palpation)
    db.flush()
    return palpation


def create_mise_bas_et_portee(
    db: Session, mise_bas: MiseBas, portee: Portee
) -> tuple[MiseBas, Portee]:
    db.add(mise_bas)
    db.flush()
    portee.mise_bas_id = mise_bas.id
    db.add(portee)
    db.flush()
    return mise_bas, portee
