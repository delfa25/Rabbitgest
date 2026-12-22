import uuid

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.session import get_db
from app.models import Utilisateur
from app.schemas.users import EmployeeCreateIn, EmployeeOut, EmployeeUpdateIn
from app.services import audit_service, employe_service

router = APIRouter(tags=["users"])


@router.get("", response_model=list[EmployeeOut])
def list_employees(
    admin: Utilisateur = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[EmployeeOut]:
    return employe_service.list_employees(db, admin)


@router.post("", response_model=EmployeeOut, status_code=status.HTTP_201_CREATED)
def create_employee(
    payload: EmployeeCreateIn,
    request: Request,
    admin: Utilisateur = Depends(require_admin),
    db: Session = Depends(get_db),
) -> EmployeeOut:
    created = employe_service.create_employee(db, admin, payload)
    audit_service.log_event(
        db,
        action="user.create",
        user=admin,
        cible_type="utilisateur",
        cible_id=created.id,
        details=f"email={created.email}, role={created.role}",
        ip_address=audit_service.extract_client_ip(request),
        commit=True,
    )
    return created


@router.patch("/{user_id}", response_model=EmployeeOut)
def update_employee(
    user_id: uuid.UUID,
    payload: EmployeeUpdateIn,
    request: Request,
    admin: Utilisateur = Depends(require_admin),
    db: Session = Depends(get_db),
) -> EmployeeOut:
    updated = employe_service.update_employee(db, admin, user_id, payload)
    audit_service.log_event(
        db,
        action="user.update",
        user=admin,
        cible_type="utilisateur",
        cible_id=updated.id,
        details=f"role={updated.role}, actif={updated.actif}",
        ip_address=audit_service.extract_client_ip(request),
        commit=True,
    )
    return updated


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_employee(
    user_id: uuid.UUID,
    request: Request,
    admin: Utilisateur = Depends(require_admin),
    db: Session = Depends(get_db),
) -> None:
    employe_service.delete_employee(db, admin, user_id)
    audit_service.log_event(
        db,
        action="user.delete",
        user=admin,
        cible_type="utilisateur",
        cible_id=user_id,
        ip_address=audit_service.extract_client_ip(request),
        commit=True,
    )
