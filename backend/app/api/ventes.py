import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import require_module_access
from app.db.session import get_db
from app.models import ModuleApp, NiveauAcces, Utilisateur
from app.schemas.ventes import VenteCreateIn, VenteOut, VenteUpdateIn
from app.services import vente_service

router = APIRouter(tags=["ventes"])

VentesReadUser = Annotated[
    Utilisateur, Depends(require_module_access(ModuleApp.VENTES, NiveauAcces.LECTURE))
]
VentesWriteUser = Annotated[
    Utilisateur, Depends(require_module_access(ModuleApp.VENTES, NiveauAcces.ECRITURE))
]


@router.get("", response_model=list[VenteOut])
def list_ventes(
    current_user: VentesReadUser,
    db: Session = Depends(get_db),
) -> list[VenteOut]:
    return vente_service.list_ventes(db, current_user.elevage_id)


@router.post("", response_model=VenteOut, status_code=status.HTTP_201_CREATED)
def create_vente(
    payload: VenteCreateIn,
    current_user: VentesWriteUser,
    db: Session = Depends(get_db),
) -> VenteOut:
    return vente_service.create_vente(db, current_user.elevage_id, payload)


@router.patch("/{vente_id}", response_model=VenteOut)
def update_vente(
    vente_id: uuid.UUID,
    payload: VenteUpdateIn,
    current_user: VentesWriteUser,
    db: Session = Depends(get_db),
) -> VenteOut:
    return vente_service.update_vente(db, vente_id, current_user.elevage_id, payload)


@router.delete("/{vente_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_vente(
    vente_id: uuid.UUID,
    current_user: VentesWriteUser,
    db: Session = Depends(get_db),
) -> None:
    vente_service.delete_vente(db, vente_id, current_user.elevage_id)
