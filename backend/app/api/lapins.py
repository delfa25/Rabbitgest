import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import require_module_access
from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.domain.lapin import SexeLapin, StatutLapin
from app.models import Lapin, ModuleApp, NiveauAcces, Utilisateur
from app.schemas.lapin import LapinCreateIn, LapinGenealogieOut, LapinOut, LapinUpdateIn
from app.services import lapin_service

router = APIRouter(tags=["lapins"])

LapinsReadUser = Annotated[
    Utilisateur, Depends(require_module_access(ModuleApp.LAPINS, NiveauAcces.LECTURE))
]
LapinsWriteUser = Annotated[
    Utilisateur, Depends(require_module_access(ModuleApp.LAPINS, NiveauAcces.ECRITURE))
]


@router.get("", response_model=list[LapinOut])
def list_lapins(
    current_user: LapinsReadUser,
    db: Session = Depends(get_db),
    sexe: SexeLapin | None = None,
    statut: StatutLapin | None = None,
    actif: bool | None = None,
    q: str | None = Query(default=None, max_length=100),
) -> list[Lapin]:
    return lapin_service.list_lapins(
        db, current_user.elevage_id, sexe=sexe, statut=statut, actif=actif, search=q
    )


@router.post("", response_model=LapinOut, status_code=status.HTTP_201_CREATED)
def create_lapin(
    payload: LapinCreateIn,
    current_user: LapinsWriteUser,
    db: Session = Depends(get_db),
) -> Lapin:
    return lapin_service.create_lapin(db, current_user.elevage_id, payload)


@router.get("/{lapin_id}", response_model=LapinOut)
def get_lapin(
    lapin_id: uuid.UUID,
    current_user: LapinsReadUser,
    db: Session = Depends(get_db),
) -> Lapin:
    return lapin_service.get_lapin(db, lapin_id, current_user.elevage_id)


@router.patch("/{lapin_id}", response_model=LapinOut)
def update_lapin(
    lapin_id: uuid.UUID,
    payload: LapinUpdateIn,
    current_user: LapinsWriteUser,
    db: Session = Depends(get_db),
) -> Lapin:
    return lapin_service.update_lapin(db, lapin_id, current_user.elevage_id, payload)


@router.delete("/{lapin_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lapin(
    lapin_id: uuid.UUID,
    current_user: LapinsWriteUser,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> None:
    lapin_service.delete_lapin(db, lapin_id, current_user.elevage_id, settings)


@router.post("/{lapin_id}/photo", response_model=LapinOut)
async def upload_photo(
    lapin_id: uuid.UUID,
    current_user: LapinsWriteUser,
    file: Annotated[UploadFile, File()],
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Lapin:
    return await lapin_service.upload_photo(
        db, lapin_id, current_user.elevage_id, file, settings
    )


@router.get("/{lapin_id}/photo")
def get_photo(
    lapin_id: uuid.UUID,
    current_user: LapinsReadUser,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> FileResponse:
    path = lapin_service.get_photo_file_path(db, lapin_id, current_user.elevage_id, settings)
    return FileResponse(path, media_type="image/webp")


@router.delete("/{lapin_id}/photo", response_model=LapinOut)
def delete_photo(
    lapin_id: uuid.UUID,
    current_user: LapinsWriteUser,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Lapin:
    return lapin_service.delete_photo(db, lapin_id, current_user.elevage_id, settings)


@router.get("/{lapin_id}/genealogie", response_model=LapinGenealogieOut)
def get_genealogie(
    lapin_id: uuid.UUID,
    current_user: LapinsReadUser,
    depth: int = Query(default=3, ge=1, le=5),
    db: Session = Depends(get_db),
) -> LapinGenealogieOut:
    return lapin_service.get_genealogie(db, lapin_id, current_user.elevage_id, depth=depth)
