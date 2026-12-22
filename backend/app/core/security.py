import base64
import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from cryptography.fernet import Fernet, InvalidToken

from app.core.config import Settings

# Paramètres par défaut d'argon2-cffi = recommandations RFC 9106 (profil bas en mémoire).
_hasher = PasswordHasher()
_JWT_ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def needs_rehash(password_hash: str) -> bool:
    """Vrai si les paramètres ont évolué : on re-hache à la prochaine connexion."""
    return _hasher.check_needs_rehash(password_hash)


def create_access_token(
    user_id: uuid.UUID,
    elevage_id: uuid.UUID,
    role: str,
    settings: Settings,
) -> str:
    """Crée un JWT d'accès de courte durée signé en HS256."""
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "elevage_id": str(elevage_id),
        "role": role,
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_minutes),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=_JWT_ALGORITHM)


def decode_access_token(token: str, settings: Settings) -> dict:
    """Décode et vérifie un JWT d'accès. Lève jwt.PyJWTError si invalide ou expiré."""
    payload = jwt.decode(token, settings.secret_key, algorithms=[_JWT_ALGORITHM])
    if payload.get("type") != "access" or "sub" not in payload or "elevage_id" not in payload:
        raise jwt.InvalidTokenError("Jeton d'accès malformé")
    return payload


def generate_refresh_token() -> str:
    """Jeton opaque aléatoire (384 bits d'entropie) pour le cookie HttpOnly."""
    return secrets.token_urlsafe(48)


def hash_refresh_token(raw_token: str) -> str:
    """Empreinte SHA-256 stockée en base (un jeton volé en BD reste inutilisable)."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _fernet_for_settings(settings: Settings) -> Fernet:
    digest = hashlib.sha256(settings.secret_key.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_totp_secret(raw_secret: str, settings: Settings) -> str:
    """Chiffre le secret TOTP au repos avec Fernet dérivé de SECRET_KEY."""
    return _fernet_for_settings(settings).encrypt(raw_secret.encode("utf-8")).decode("utf-8")


def decrypt_totp_secret(token: str, settings: Settings) -> str:
    """Déchiffre le secret TOTP stocké en base."""
    try:
        return _fernet_for_settings(settings).decrypt(token.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError("Secret 2FA illisible") from exc
