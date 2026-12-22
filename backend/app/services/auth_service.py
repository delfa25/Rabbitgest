import base64
from datetime import UTC, datetime, timedelta
from io import BytesIO

import pyotp
import qrcode
from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import (
    create_access_token,
    decrypt_totp_secret,
    encrypt_totp_secret,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    needs_rehash,
    verify_password,
)
from app.models import ModuleApp, NiveauAcces, Role, Utilisateur, UtilisateurPermission
from app.repositories import utilisateur_repo
from app.schemas.auth import (
    LoginIn,
    RegisterIn,
    TokenOut,
    TotpSetupOut,
    UserWithPermissionsOut,
)
from app.services import audit_service


def _as_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt


def build_effective_permissions(
    role: str, rows: list[UtilisateurPermission]
) -> dict[ModuleApp, NiveauAcces]:
    """Calcule la matrice complète des droits par module pour un utilisateur."""
    if role == Role.ADMIN.value:
        return {module: NiveauAcces.ECRITURE for module in ModuleApp}

    result = {module: NiveauAcces.AUCUN for module in ModuleApp}
    for row in rows:
        result[ModuleApp(row.module)] = NiveauAcces(row.niveau)
    return result


def get_user_with_permissions(db: Session, user: Utilisateur) -> UserWithPermissionsOut:
    rows = utilisateur_repo.list_permissions_for_user(db, user.id, user.elevage_id)
    perms = build_effective_permissions(user.role, rows)
    elevage = utilisateur_repo.get_elevage_by_id(db, user.elevage_id)
    return UserWithPermissionsOut(
        id=user.id,
        email=user.email,
        role=user.role,
        elevage_id=user.elevage_id,
        elevage_nom=elevage.nom if elevage else "Mon élevage",
        actif=user.actif,
        totp_enabled=user.totp_enabled,
        permissions=perms,
    )


def register_elevage(
    db: Session, payload: RegisterIn, settings: Settings, *, ip_address: str | None = None
) -> Utilisateur:
    if not settings.registration_open:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Les inscriptions sont fermées")

    email = payload.email.lower()
    if utilisateur_repo.get_user_by_email(db, email):
        raise HTTPException(status.HTTP_409_CONFLICT, "Cet e-mail est déjà utilisé")

    user = utilisateur_repo.create_elevage_and_admin(
        db,
        nom_elevage=payload.nom_elevage.strip(),
        email=email,
        password_hash=hash_password(payload.password),
        role=Role.ADMIN.value,
    )
    try:
        db.flush()
        audit_service.log_event(
            db,
            action="auth.register",
            user=user,
            cible_type="elevage",
            cible_id=user.elevage_id,
            ip_address=ip_address,
        )
        db.commit()
    except IntegrityError:  # deux inscriptions simultanées avec le même e-mail
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Cet e-mail est déjà utilisé") from None
    return user


def _issue_session(
    db: Session, user: Utilisateur, settings: Settings
) -> tuple[TokenOut, str]:
    now = datetime.now(UTC)
    raw_refresh = generate_refresh_token()
    utilisateur_repo.create_refresh_token(
        db,
        user_id=user.id,
        elevage_id=user.elevage_id,
        token_hash=hash_refresh_token(raw_refresh),
        expires_at=now + timedelta(days=settings.refresh_token_days),
    )
    access_token = create_access_token(user.id, user.elevage_id, user.role, settings)
    user_out = get_user_with_permissions(db, user)
    token_out = TokenOut(
        access_token=access_token,
        expires_in=settings.access_token_minutes * 60,
        user=user_out,
    )
    return token_out, raw_refresh


def _verify_totp_code(user: Utilisateur, code: str, settings: Settings) -> bool:
    if not user.totp_secret_encrypted:
        return False
    secret = decrypt_totp_secret(user.totp_secret_encrypted, settings)
    cleaned = code.strip().replace(" ", "")
    return pyotp.TOTP(secret).verify(cleaned, valid_window=1)


def login_user(
    db: Session, payload: LoginIn, settings: Settings, *, ip_address: str | None = None
) -> tuple[TokenOut, str]:
    user = utilisateur_repo.get_user_by_email(db, payload.email)
    if user is None or not verify_password(payload.password, user.mot_de_passe_hash):
        if user is not None:
            audit_service.log_event(
                db,
                action="auth.login_failed",
                user=user,
                details="Mot de passe incorrect",
                ip_address=ip_address,
                commit=True,
            )
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Identifiants invalides")

    if not user.actif:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Compte désactivé")

    if user.totp_enabled:
        if not payload.totp_code:
            raise HTTPException(
                status.HTTP_401_UNAUTHORIZED,
                "Code 2FA requis",
                headers={"X-2FA-Required": "true"},
            )
        if not _verify_totp_code(user, payload.totp_code, settings):
            audit_service.log_event(
                db,
                action="auth.login_2fa_failed",
                user=user,
                ip_address=ip_address,
                commit=True,
            )
            raise HTTPException(
                status.HTTP_401_UNAUTHORIZED,
                "Code 2FA invalide",
                headers={"X-2FA-Required": "true"},
            )

    if needs_rehash(user.mot_de_passe_hash):
        user.mot_de_passe_hash = hash_password(payload.password)

    token_out, raw_refresh = _issue_session(db, user, settings)
    audit_service.log_event(
        db,
        action="auth.login",
        user=user,
        ip_address=ip_address,
    )
    db.commit()
    return token_out, raw_refresh


def setup_totp(db: Session, user: Utilisateur, settings: Settings) -> TotpSetupOut:
    secret = pyotp.random_base32()
    user.totp_secret_encrypted = encrypt_totp_secret(secret, settings)
    user.totp_enabled = False
    db.commit()

    elevage = utilisateur_repo.get_elevage_by_id(db, user.elevage_id)
    issuer = f"Cuniculture - {elevage.nom}" if elevage else "Cuniculture"
    uri = pyotp.TOTP(secret).provisioning_uri(name=user.email, issuer_name=issuer)

    img = qrcode.make(uri)
    buf = BytesIO()
    img.save(buf, format="PNG")
    qr_b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return TotpSetupOut(
        secret=secret,
        otpauth_uri=uri,
        qr_data_url=f"data:image/png;base64,{qr_b64}",
    )


def enable_totp(
    db: Session, user: Utilisateur, code: str, settings: Settings, *, ip_address: str | None = None
) -> UserWithPermissionsOut:
    if not _verify_totp_code(user, code, settings):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Code TOTP invalide")
    user.totp_enabled = True
    audit_service.log_event(
        db,
        action="auth.2fa_enabled",
        user=user,
        ip_address=ip_address,
    )
    db.commit()
    return get_user_with_permissions(db, user)


def disable_totp(
    db: Session,
    user: Utilisateur,
    password: str,
    code: str,
    settings: Settings,
    *,
    ip_address: str | None = None,
) -> UserWithPermissionsOut:
    if not verify_password(password, user.mot_de_passe_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Mot de passe invalide")
    if user.totp_enabled and not _verify_totp_code(user, code, settings):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Code TOTP invalide")

    user.totp_enabled = False
    user.totp_secret_encrypted = None
    audit_service.log_event(
        db,
        action="auth.2fa_disabled",
        user=user,
        ip_address=ip_address,
    )
    db.commit()
    return get_user_with_permissions(db, user)


def refresh_session(
    db: Session, raw_refresh: str | None, settings: Settings
) -> tuple[TokenOut, str]:
    if not raw_refresh:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Jeton de rafraîchissement manquant")

    now = datetime.now(UTC)
    record = utilisateur_repo.get_refresh_token_by_hash(db, hash_refresh_token(raw_refresh))
    if record is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session invalide")

    if record.revoked_at is not None:
        # Réutilisation d'un jeton déjà tourné : on révoque toute la session par sécurité.
        utilisateur_repo.revoke_all_user_refresh_tokens(
            db, record.utilisateur_id, record.elevage_id, now
        )
        db.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session révoquée")

    if _as_utc(record.expires_at) <= now:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session expirée")

    user = utilisateur_repo.get_user_by_id_in_elevage(
        db, record.utilisateur_id, record.elevage_id
    )
    if user is None or not user.actif:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Utilisateur inactif ou introuvable")

    record.revoked_at = now
    token_out, new_raw_refresh = _issue_session(db, user, settings)
    db.commit()
    return token_out, new_raw_refresh


def logout_session(db: Session, raw_refresh: str | None) -> None:
    if not raw_refresh:
        return
    record = utilisateur_repo.get_refresh_token_by_hash(db, hash_refresh_token(raw_refresh))
    if record is not None and record.revoked_at is None:
        record.revoked_at = datetime.now(UTC)
        db.commit()
