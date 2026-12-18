import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterIn(BaseModel):
    email: EmailStr
    # 12 mini (brute-force) ; 128 maxi (pas de mots de passe géants envoyés à Argon2)
    password: str = Field(min_length=12, max_length=128)
    nom_elevage: str = Field(min_length=2, max_length=100)


class UserOut(BaseModel):
    """Jamais de mot de passe ni de hash dans une réponse."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    role: str
    elevage_id: uuid.UUID
