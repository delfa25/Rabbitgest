import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import require_module_access
from app.db.session import get_db
from app.models import ModuleApp, NiveauAcces, Utilisateur
from app.schemas.engraissement import (
    GenererLapereauxIn,
    MortaliteEngraissementIn,
    PeseeCreateIn,
    PeseeOut,
    PorteeDetailOut,
    PorteeUpdateIn,
    RationnementOut,
    SevrageIn,
)
from app.services import engraissement_service

router = APIRouter(tags=["engraissement"])

EngraissementReadUser = Annotated[
    Utilisateur, Depends(require_module_access(ModuleApp.ENGRAISSEMENT, NiveauAcces.LECTURE))
]
EngraissementWriteUser = Annotated[
    Utilisateur, Depends(require_module_access(ModuleApp.ENGRAISSEMENT, NiveauAcces.ECRITURE))
]
LapinsWriteUser = Annotated[
    Utilisateur, Depends(require_module_access(ModuleApp.LAPINS, NiveauAcces.ECRITURE))
]


@router.get("/portees", response_model=list[PorteeDetailOut])
def list_portees(
    current_user: EngraissementReadUser,
    db: Session = Depends(get_db),
) -> list[PorteeDetailOut]:
    return engraissement_service.list_portees(db, current_user.elevage_id)


@router.post("/portees/{portee_id}/sevrage", response_model=PorteeDetailOut)
def record_sevrage(
    portee_id: uuid.UUID,
    payload: SevrageIn,
    current_user: EngraissementWriteUser,
    db: Session = Depends(get_db),
) -> PorteeDetailOut:
    return engraissement_service.record_sevrage(
        db, portee_id, current_user.elevage_id, payload
    )


@router.post("/portees/{portee_id}/mortalite", response_model=PorteeDetailOut)
def update_mortalite(
    portee_id: uuid.UUID,
    payload: MortaliteEngraissementIn,
    current_user: EngraissementWriteUser,
    db: Session = Depends(get_db),
) -> PorteeDetailOut:
    return engraissement_service.update_mortalite_engraissement(
        db, portee_id, current_user.elevage_id, payload
    )


@router.post(
    "/portees/{portee_id}/pesees",
    response_model=PeseeOut,
    status_code=status.HTTP_201_CREATED,
)
def add_pesee(
    portee_id: uuid.UUID,
    payload: PeseeCreateIn,
    current_user: EngraissementWriteUser,
    db: Session = Depends(get_db),
) -> PeseeOut:
    return engraissement_service.add_pesee(
        db, portee_id, current_user.elevage_id, payload
    )


@router.patch("/portees/{portee_id}", response_model=PorteeDetailOut)
def update_portee(
    portee_id: uuid.UUID,
    payload: PorteeUpdateIn,
    current_user: EngraissementWriteUser,
    db: Session = Depends(get_db),
) -> PorteeDetailOut:
    return engraissement_service.update_portee(
        db, portee_id, current_user.elevage_id, payload
    )


@router.post("/portees/{portee_id}/generer-lapereaux", response_model=PorteeDetailOut)
def generer_lapereaux(
    portee_id: uuid.UUID,
    payload: GenererLapereauxIn,
    current_user: EngraissementWriteUser,
    _: LapinsWriteUser,
    db: Session = Depends(get_db),
) -> PorteeDetailOut:
    return engraissement_service.generer_lapereaux_depuis_portee(
        db, portee_id, current_user.elevage_id, payload
    )


@router.delete("/portees/{portee_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_portee(
    portee_id: uuid.UUID,
    current_user: EngraissementWriteUser,
    db: Session = Depends(get_db),
) -> None:
    engraissement_service.delete_portee(db, portee_id, current_user.elevage_id)


@router.delete("/pesees/{pesee_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_pesee(
    pesee_id: uuid.UUID,
    current_user: EngraissementWriteUser,
    db: Session = Depends(get_db),
) -> None:
    engraissement_service.delete_pesee(db, pesee_id, current_user.elevage_id)


@router.get("/rationnement", response_model=RationnementOut)
def get_rationnement(
    current_user: EngraissementReadUser,
    date_calcul: date | None = None,
    db: Session = Depends(get_db),
) -> RationnementOut:
    return engraissement_service.get_rationnement(
        db, current_user.elevage_id, date_calcul or date.today()
    )
