import datetime as dt
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import require_module_access
from app.db.session import get_db
from app.models import ModuleApp, NiveauAcces, Utilisateur
from app.schemas.reproduction import (
    ConsanguiniteAnalyseOut,
    MiseBasCreateIn,
    MiseBasOut,
    PalpationCreateIn,
    PalpationOut,
    RatioOut,
    ReproductionResumeOut,
    SaillieCreateIn,
    SaillieOut,
    SaillieUpdateIn,
)
from app.services import reproduction_service

router = APIRouter(tags=["reproduction"])

ReproReadUser = Annotated[
    Utilisateur, Depends(require_module_access(ModuleApp.REPRODUCTION, NiveauAcces.LECTURE))
]
ReproWriteUser = Annotated[
    Utilisateur, Depends(require_module_access(ModuleApp.REPRODUCTION, NiveauAcces.ECRITURE))
]


@router.get("/saillies", response_model=list[SaillieOut])
def list_saillies(
    current_user: ReproReadUser,
    db: Session = Depends(get_db),
) -> list[SaillieOut]:
    return reproduction_service.list_saillies(db, current_user.elevage_id)


@router.post("/saillies", response_model=SaillieOut, status_code=status.HTTP_201_CREATED)
def create_saillie(
    payload: SaillieCreateIn,
    current_user: ReproWriteUser,
    db: Session = Depends(get_db),
) -> SaillieOut:
    return reproduction_service.create_saillie(db, current_user.elevage_id, payload)


@router.patch("/saillies/{saillie_id}", response_model=SaillieOut)
def update_saillie(
    saillie_id: uuid.UUID,
    payload: SaillieUpdateIn,
    current_user: ReproWriteUser,
    db: Session = Depends(get_db),
) -> SaillieOut:
    return reproduction_service.update_saillie(db, saillie_id, current_user.elevage_id, payload)


@router.delete("/saillies/{saillie_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_saillie(
    saillie_id: uuid.UUID,
    current_user: ReproWriteUser,
    db: Session = Depends(get_db),
) -> None:
    reproduction_service.delete_saillie(db, saillie_id, current_user.elevage_id)


@router.post(
    "/saillies/{saillie_id}/palpation",
    response_model=PalpationOut,
    status_code=status.HTTP_201_CREATED,
)
def record_palpation(
    saillie_id: uuid.UUID,
    payload: PalpationCreateIn,
    current_user: ReproWriteUser,
    db: Session = Depends(get_db),
) -> PalpationOut:
    return reproduction_service.record_palpation(
        db, saillie_id, current_user.elevage_id, payload
    )


@router.post(
    "/saillies/{saillie_id}/mise-bas",
    response_model=MiseBasOut,
    status_code=status.HTTP_201_CREATED,
)
def record_mise_bas(
    saillie_id: uuid.UUID,
    payload: MiseBasCreateIn,
    current_user: ReproWriteUser,
    db: Session = Depends(get_db),
) -> MiseBasOut:
    return reproduction_service.record_mise_bas(
        db, saillie_id, current_user.elevage_id, payload
    )


@router.get("/ratio", response_model=RatioOut)
def get_ratio(
    current_user: ReproReadUser,
    db: Session = Depends(get_db),
) -> RatioOut:
    return reproduction_service.get_ratio(db, current_user.elevage_id)


@router.get("/resume", response_model=ReproductionResumeOut)
def get_resume(
    current_user: ReproReadUser,
    db: Session = Depends(get_db),
) -> ReproductionResumeOut:
    return reproduction_service.get_resume(db, current_user.elevage_id)


@router.get("/consanguinite", response_model=ConsanguiniteAnalyseOut)
def get_consanguinite(
    current_user: ReproReadUser,
    date_reference: dt.date | None = None,
    db: Session = Depends(get_db),
) -> ConsanguiniteAnalyseOut:
    return reproduction_service.get_analyse_consanguinite(
        db, current_user.elevage_id, date_reference or dt.date.today()
    )
