from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.security import hash_password
from app.db.session import get_db
from app.models import Elevage, Role, Utilisateur
from app.schemas.auth import RegisterIn, UserOut

router = APIRouter(tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterIn,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Utilisateur:
    if not settings.registration_open:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Les inscriptions sont fermées")

    email = payload.email.lower()
    if db.scalar(select(Utilisateur.id).where(Utilisateur.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Cet e-mail est déjà utilisé")

    elevage = Elevage(nom=payload.nom_elevage.strip())
    db.add(elevage)
    db.flush()  # obtient elevage.id sans valider la transaction
    user = Utilisateur(
        email=email,
        mot_de_passe_hash=hash_password(payload.password),
        role=Role.ADMIN.value,  # le créateur de l'élevage en est l'administrateur
        elevage_id=elevage.id,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # deux inscriptions simultanées avec le même e-mail
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Cet e-mail est déjà utilisé") from None
    return user
