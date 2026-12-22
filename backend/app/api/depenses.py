import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import require_module_access
from app.db.session import get_db
from app.domain.dashboard import TypeDepense
from app.models import ModuleApp, NiveauAcces, Utilisateur
from app.schemas.depense import (
    DepenseCreateIn,
    DepenseOut,
    DepensesResumeOut,
    DepenseUpdateIn,
)
from app.services import depense_service

router = APIRouter(tags=["depenses"])

DepensesReadUser = Annotated[
    Utilisateur, Depends(require_module_access(ModuleApp.DEPENSES, NiveauAcces.LECTURE))
]
DepensesWriteUser = Annotated[
    Utilisateur, Depends(require_module_access(ModuleApp.DEPENSES, NiveauAcces.ECRITURE))
]


@router.get("", response_model=list[DepenseOut])
def list_depenses(
    current_user: DepensesReadUser,
    type: TypeDepense | None = None,
    db: Session = Depends(get_db),
) -> list[DepenseOut]:
    return depense_service.list_depenses(db, current_user.elevage_id, type_depense=type)


@router.get("/resume", response_model=DepensesResumeOut)
def get_resume(
    current_user: DepensesReadUser,
    db: Session = Depends(get_db),
) -> DepensesResumeOut:
    return depense_service.get_resume(db, current_user.elevage_id)


@router.post("", response_model=DepenseOut, status_code=status.HTTP_201_CREATED)
def create_depense(
    payload: DepenseCreateIn,
    current_user: DepensesWriteUser,
    db: Session = Depends(get_db),
) -> DepenseOut:
    return depense_service.create_depense(db, current_user.elevage_id, payload)


@router.patch("/{depense_id}", response_model=DepenseOut)
def update_depense(
    depense_id: uuid.UUID,
    payload: DepenseUpdateIn,
    current_user: DepensesWriteUser,
    db: Session = Depends(get_db),
) -> DepenseOut:
    return depense_service.update_depense(db, depense_id, current_user.elevage_id, payload)


@router.delete("/{depense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_depense(
    depense_id: uuid.UUID,
    current_user: DepensesWriteUser,
    db: Session = Depends(get_db),
) -> None:
    depense_service.delete_depense(db, depense_id, current_user.elevage_id)
