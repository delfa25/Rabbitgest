import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.permission import ModuleApp, NiveauAcces


class RegisterIn(BaseModel):
    email: EmailStr
    # 12 mini (brute-force) ; 128 maxi (pas de mots de passe géants envoyés à Argon2)
    password: str = Field(min_length=12, max_length=128)
    nom_elevage: str = Field(min_length=2, max_length=100)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    totp_code: str | None = Field(default=None, min_length=6, max_length=10)


class UserOut(BaseModel):
    """Jamais de mot de passe ni de hash dans une réponse."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    role: str
    elevage_id: uuid.UUID
    actif: bool
    totp_enabled: bool = False


class UserWithPermissionsOut(UserOut):
    elevage_nom: str
    permissions: dict[ModuleApp, NiveauAcces]


class TotpSetupOut(BaseModel):
    secret: str
    otpauth_uri: str
    qr_data_url: str


class TotpVerifyIn(BaseModel):
    code: str = Field(min_length=6, max_length=10)


class TotpDisableIn(BaseModel):
    password: str = Field(min_length=1, max_length=128)
    code: str = Field(min_length=6, max_length=10)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"  # noqa: S105
    expires_in: int
    user: UserWithPermissionsOut
