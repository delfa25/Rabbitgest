import uuid

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models import ModuleApp, NiveauAcces, Role, Utilisateur
from app.repositories import utilisateur_repo
from app.services.auth_service import build_effective_permissions

_bearer_scheme = HTTPBearer(auto_error=False)
_NIVEAU_POIDS = {
    NiveauAcces.AUCUN: 0,
    NiveauAcces.LECTURE: 1,
    NiveauAcces.ECRITURE: 2,
}


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Utilisateur:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentification requise",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = decode_access_token(credentials.credentials, settings)
        user_id = uuid.UUID(payload["sub"])
        elevage_id = uuid.UUID(payload["elevage_id"])
    except (jwt.PyJWTError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Jeton d'accès invalide ou expiré",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None

    user = utilisateur_repo.get_user_by_id_in_elevage(db, user_id, elevage_id)
    if user is None or not user.actif:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Utilisateur introuvable ou désactivé",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def require_admin(current_user: Utilisateur = Depends(get_current_user)) -> Utilisateur:
    if current_user.role != Role.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Action réservée à l'administrateur de l'élevage",
        )
    return current_user


def require_module_access(module: ModuleApp, minimum: NiveauAcces):
    """Dépendance FastAPI vérifiant les droits d'un utilisateur sur un module donné."""

    def _guard(
        current_user: Utilisateur = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> Utilisateur:
        rows = utilisateur_repo.list_permissions_for_user(
            db, current_user.id, current_user.elevage_id
        )
        perms = build_effective_permissions(current_user.role, rows)
        if _NIVEAU_POIDS[perms[module]] < _NIVEAU_POIDS[minimum]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Droit '{minimum.value}' requis sur le module '{module.value}'",
            )
        return current_user

    return _guard
