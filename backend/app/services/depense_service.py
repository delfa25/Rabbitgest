import uuid
from collections import defaultdict
from datetime import date

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.domain.dashboard import TypeDepense, intervalle_moyen_achats_jours
from app.models import Depense
from app.repositories import depense_repo
from app.schemas.depense import (
    DepenseCreateIn,
    DepenseOut,
    DepensesResumeOut,
    DepenseStatsTypeOut,
    DepenseUpdateIn,
)


def _to_out(depense: Depense) -> DepenseOut:
    return DepenseOut(
        id=depense.id,
        elevage_id=depense.elevage_id,
        libelle=depense.libelle,
        type=depense.type,
        montant=float(depense.montant),
        date=depense.date,
        created_at=depense.created_at,
    )


def list_depenses(
    db: Session, elevage_id: uuid.UUID, *, type_depense: TypeDepense | None = None
) -> list[DepenseOut]:
    rows = depense_repo.list_depenses(
        db, elevage_id, type_depense=type_depense.value if type_depense else None
    )
    return [_to_out(d) for d in rows]


def create_depense(
    db: Session, elevage_id: uuid.UUID, payload: DepenseCreateIn
) -> DepenseOut:
    libelle = payload.libelle.strip()
    if not libelle:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Le libellé est requis")
    depense = Depense(
        elevage_id=elevage_id,
        libelle=libelle,
        type=payload.type.value,
        montant=payload.montant,
        date=payload.date,
    )
    depense_repo.create_depense(db, depense)
    db.commit()
    db.refresh(depense)
    return _to_out(depense)


def update_depense(
    db: Session, depense_id: uuid.UUID, elevage_id: uuid.UUID, payload: DepenseUpdateIn
) -> DepenseOut:
    depense = depense_repo.get_depense_by_id(db, depense_id, elevage_id)
    if depense is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Dépense introuvable")
    fields = payload.model_fields_set
    if "libelle" in fields and payload.libelle is not None:
        libelle = payload.libelle.strip()
        if not libelle:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Le libellé est requis")
        depense.libelle = libelle
    if "type" in fields and payload.type is not None:
        depense.type = payload.type.value
    if "montant" in fields and payload.montant is not None:
        depense.montant = payload.montant
    if "date" in fields and payload.date is not None:
        depense.date = payload.date

    db.commit()
    db.refresh(depense)
    return _to_out(depense)


def delete_depense(db: Session, depense_id: uuid.UUID, elevage_id: uuid.UUID) -> None:
    depense = depense_repo.get_depense_by_id(db, depense_id, elevage_id)
    if depense is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Dépense introuvable")
    depense_repo.delete_depense(db, depense)
    db.commit()


def get_resume(db: Session, elevage_id: uuid.UUID) -> DepensesResumeOut:
    rows = depense_repo.list_depenses(db, elevage_id)
    dates_by_type: dict[TypeDepense, list[date]] = defaultdict(list)
    totals_by_type: dict[TypeDepense, float] = defaultdict(float)

    for row in rows:
        t = TypeDepense(row.type)
        dates_by_type[t].append(row.date)
        totals_by_type[t] += float(row.montant)

    par_type = [
        DepenseStatsTypeOut(
            type=t,
            nombre=len(dates_by_type[t]),
            total=round(totals_by_type[t], 2),
            intervalle_moyen_jours=intervalle_moyen_achats_jours(dates_by_type[t]),
        )
        for t in TypeDepense
    ]

    return DepensesResumeOut(
        total_depenses=round(sum(float(r.montant) for r in rows), 2),
        nombre_depenses=len(rows),
        intervalle_moyen_global_jours=intervalle_moyen_achats_jours([r.date for r in rows]),
        par_type=par_type,
    )
