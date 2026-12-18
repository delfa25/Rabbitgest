from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

# Paramètres par défaut d'argon2-cffi = recommandations RFC 9106 (profil bas en mémoire).
_hasher = PasswordHasher()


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
