import uuid
from collections import defaultdict
from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import ModuleApp, NiveauAcces, Role, Utilisateur
from app.repositories import utilisateur_repo
from app.schemas.users import EmployeeCreateIn, EmployeeOut, EmployeeUpdateIn
from app.services.auth_service import build_effective_permissions


def _validate_module_permissions(
    role: str, permissions: dict[ModuleApp, NiveauAcces]
) -> dict[str, str]:
    if permissions.get(ModuleApp.EMPLOYES, NiveauAcces.AUCUN) != NiveauAcces.AUCUN:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "La gestion des employés est réservée à l'administrateur",
        )
    if role == Role.LECTEUR.value and any(
        niveau == NiveauAcces.ECRITURE for niveau in permissions.values()
    ):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Le rôle lecteur ne peut pas recevoir de droits en écriture",
        )
    return {module.value: niveau.value for module, niveau in permissions.items()}


def _to_employee_out(user: Utilisateur, rows: list) -> EmployeeOut:
    return EmployeeOut(
        id=user.id,
        email=user.email,
        role=user.role,
        elevage_id=user.elevage_id,
        actif=user.actif,
        permissions=build_effective_permissions(user.role, rows),
    )


def list_employees(db: Session, admin: Utilisateur) -> list[EmployeeOut]:
    users = utilisateur_repo.list_users_in_elevage(db, admin.elevage_id)
    all_perms = utilisateur_repo.list_permissions_for_elevage(db, admin.elevage_id)
    by_user: dict[uuid.UUID, list] = defaultdict(list)
    for row in all_perms:
        by_user[row.utilisateur_id].append(row)
    return [_to_employee_out(u, by_user[u.id]) for u in users]


def create_employee(
    db: Session, admin: Utilisateur, payload: EmployeeCreateIn
) -> EmployeeOut:
    email = payload.email.lower()
    if utilisateur_repo.get_user_by_email(db, email):
        raise HTTPException(status.HTTP_409_CONFLICT, "Cet e-mail est déjà utilisé")

    validated_perms = _validate_module_permissions(payload.role, payload.permissions)
    user = utilisateur_repo.create_employee_in_elevage(
        db,
        elevage_id=admin.elevage_id,
        email=email,
        password_hash=hash_password(payload.password),
        role=payload.role,
    )
    utilisateur_repo.replace_permissions(db, user.id, admin.elevage_id, validated_perms)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Cet e-mail est déjà utilisé") from None

    rows = utilisateur_repo.list_permissions_for_user(db, user.id, admin.elevage_id)
    return _to_employee_out(user, rows)


def update_employee(
    db: Session, admin: Utilisateur, user_id: uuid.UUID, payload: EmployeeUpdateIn
) -> EmployeeOut:
    user = utilisateur_repo.get_user_by_id_in_elevage(db, user_id, admin.elevage_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Employé introuvable")
    if user.role == Role.ADMIN.value:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Le compte administrateur ne peut pas être rétrogradé ici",
        )

    target_role = payload.role if payload.role is not None else user.role
    if payload.permissions is not None:
        validated_perms = _validate_module_permissions(target_role, payload.permissions)
        utilisateur_repo.replace_permissions(db, user.id, admin.elevage_id, validated_perms)
    elif payload.role == Role.LECTEUR.value:
        existing_rows = utilisateur_repo.list_permissions_for_user(db, user.id, admin.elevage_id)
        existing_map = {ModuleApp(r.module): NiveauAcces(r.niveau) for r in existing_rows}
        _validate_module_permissions(target_role, existing_map)

    if payload.role is not None:
        user.role = payload.role
    if payload.actif is not None:
        user.actif = payload.actif
        if payload.actif is False:
            utilisateur_repo.revoke_all_user_refresh_tokens(
                db, user.id, admin.elevage_id, datetime.now(UTC)
            )

    db.commit()
    rows = utilisateur_repo.list_permissions_for_user(db, user.id, admin.elevage_id)
    return _to_employee_out(user, rows)


def delete_employee(db: Session, admin: Utilisateur, user_id: uuid.UUID) -> None:
    user = utilisateur_repo.get_user_by_id_in_elevage(db, user_id, admin.elevage_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Employé introuvable")
    if user.id == admin.id or user.role == Role.ADMIN.value:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Le compte administrateur ne peut pas être supprimé",
        )
    utilisateur_repo.delete_user(db, user)
    db.commit()
