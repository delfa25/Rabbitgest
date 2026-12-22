from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import require_module_access
from app.db.session import get_db
from app.models import ModuleApp, NiveauAcces, Utilisateur
from app.schemas.parametres import ParametresOut, ParametresUpdateIn
from app.services import audit_service, parametre_service

router = APIRouter(tags=["parametres"])

ParamReadUser = Annotated[
    Utilisateur, Depends(require_module_access(ModuleApp.PARAMETRES, NiveauAcces.LECTURE))
]
ParamWriteUser = Annotated[
    Utilisateur, Depends(require_module_access(ModuleApp.PARAMETRES, NiveauAcces.ECRITURE))
]


@router.get("", response_model=ParametresOut)
def get_parametres(
    current_user: ParamReadUser,
    db: Session = Depends(get_db),
) -> ParametresOut:
    return parametre_service.get_parametres(db, current_user.elevage_id)


@router.put("", response_model=ParametresOut)
def update_parametres(
    payload: ParametresUpdateIn,
    request: Request,
    current_user: ParamWriteUser,
    db: Session = Depends(get_db),
) -> ParametresOut:
    res = parametre_service.update_parametres(db, current_user.elevage_id, payload)
    audit_service.log_event(
        db,
        action="parametres.update",
        user=current_user,
        cible_type="parametre",
        details=", ".join(sorted(payload.parametres.keys())),
        ip_address=audit_service.extract_client_ip(request),
        commit=True,
    )
    return res


@router.delete("", response_model=ParametresOut)
def reset_parametres(
    request: Request,
    current_user: ParamWriteUser,
    db: Session = Depends(get_db),
) -> ParametresOut:
    res = parametre_service.reset_parametres(db, current_user.elevage_id)
    audit_service.log_event(
        db,
        action="parametres.reset",
        user=current_user,
        cible_type="parametre",
        ip_address=audit_service.extract_client_ip(request),
        commit=True,
    )
    return res
