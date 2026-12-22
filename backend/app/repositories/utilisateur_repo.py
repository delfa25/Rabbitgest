import uuid
from datetime import datetime

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.models import Elevage, RefreshToken, Utilisateur, UtilisateurPermission


def get_elevage_by_id(db: Session, elevage_id: uuid.UUID) -> Elevage | None:
    return db.scalar(select(Elevage).where(Elevage.id == elevage_id))


def get_user_by_email(db: Session, email: str) -> Utilisateur | None:
    return db.scalar(select(Utilisateur).where(Utilisateur.email == email.lower()))


def get_user_by_id_in_elevage(
    db: Session, user_id: uuid.UUID, elevage_id: uuid.UUID
) -> Utilisateur | None:
    return db.scalar(
        select(Utilisateur).where(
            Utilisateur.id == user_id,
            Utilisateur.elevage_id == elevage_id,
        )
    )


def list_users_in_elevage(db: Session, elevage_id: uuid.UUID) -> list[Utilisateur]:
    return list(
        db.scalars(
            select(Utilisateur)
            .where(Utilisateur.elevage_id == elevage_id)
            .order_by(Utilisateur.created_at)
        )
    )


def create_elevage_and_admin(
    db: Session, nom_elevage: str, email: str, password_hash: str, role: str
) -> Utilisateur:
    elevage = Elevage(nom=nom_elevage)
    db.add(elevage)
    db.flush()
    user = Utilisateur(
        email=email.lower(),
        mot_de_passe_hash=password_hash,
        role=role,
        elevage_id=elevage.id,
    )
    db.add(user)
    return user


def create_employee_in_elevage(
    db: Session,
    elevage_id: uuid.UUID,
    email: str,
    password_hash: str,
    role: str,
) -> Utilisateur:
    user = Utilisateur(
        email=email.lower(),
        mot_de_passe_hash=password_hash,
        role=role,
        elevage_id=elevage_id,
    )
    db.add(user)
    db.flush()
    return user


def delete_user(db: Session, user: Utilisateur) -> None:
    db.delete(user)


def list_permissions_for_user(
    db: Session, user_id: uuid.UUID, elevage_id: uuid.UUID
) -> list[UtilisateurPermission]:
    return list(
        db.scalars(
            select(UtilisateurPermission).where(
                UtilisateurPermission.utilisateur_id == user_id,
                UtilisateurPermission.elevage_id == elevage_id,
            )
        )
    )


def list_permissions_for_elevage(
    db: Session, elevage_id: uuid.UUID
) -> list[UtilisateurPermission]:
    return list(
        db.scalars(
            select(UtilisateurPermission).where(UtilisateurPermission.elevage_id == elevage_id)
        )
    )


def replace_permissions(
    db: Session,
    user_id: uuid.UUID,
    elevage_id: uuid.UUID,
    permissions: dict[str, str],
) -> None:
    db.execute(
        delete(UtilisateurPermission).where(
            UtilisateurPermission.utilisateur_id == user_id,
            UtilisateurPermission.elevage_id == elevage_id,
        )
    )
    for module, niveau in permissions.items():
        if niveau != "aucun":
            db.add(
                UtilisateurPermission(
                    elevage_id=elevage_id,
                    utilisateur_id=user_id,
                    module=module,
                    niveau=niveau,
                )
            )


def create_refresh_token(
    db: Session,
    user_id: uuid.UUID,
    elevage_id: uuid.UUID,
    token_hash: str,
    expires_at: datetime,
) -> RefreshToken:
    token = RefreshToken(
        elevage_id=elevage_id,
        utilisateur_id=user_id,
        token_hash=token_hash,
        expires_at=expires_at,
    )
    db.add(token)
    return token


def get_refresh_token_by_hash(db: Session, token_hash: str) -> RefreshToken | None:
    return db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))


def revoke_all_user_refresh_tokens(
    db: Session, user_id: uuid.UUID, elevage_id: uuid.UUID, now: datetime
) -> None:
    db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.utilisateur_id == user_id,
            RefreshToken.elevage_id == elevage_id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )
