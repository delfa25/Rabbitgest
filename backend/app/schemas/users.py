import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.permission import ModuleApp, NiveauAcces


class EmployeeCreateIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    role: Literal["eleveur", "lecteur"] = "eleveur"
    permissions: dict[ModuleApp, NiveauAcces] = Field(default_factory=dict)


class EmployeeUpdateIn(BaseModel):
    role: Literal["eleveur", "lecteur"] | None = None
    actif: bool | None = None
    permissions: dict[ModuleApp, NiveauAcces] | None = None


class EmployeeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    role: str
    elevage_id: uuid.UUID
    actif: bool
    permissions: dict[ModuleApp, NiveauAcces]
