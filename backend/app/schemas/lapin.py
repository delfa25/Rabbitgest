import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, computed_field

from app.domain.lapin import SexeLapin, StatutLapin


class LapinCreateIn(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    nom: str | None = Field(default=None, max_length=100)
    sexe: SexeLapin
    race: str | None = Field(default=None, max_length=100)
    couleur: str | None = Field(default=None, max_length=100)
    date_naissance: date | None = None
    mere_id: uuid.UUID | None = None
    pere_id: uuid.UUID | None = None
    statut: StatutLapin | None = None


class LapinUpdateIn(BaseModel):
    code: str | None = Field(default=None, min_length=1, max_length=50)
    nom: str | None = Field(default=None, max_length=100)
    sexe: SexeLapin | None = None
    race: str | None = Field(default=None, max_length=100)
    couleur: str | None = Field(default=None, max_length=100)
    date_naissance: date | None = None
    mere_id: uuid.UUID | None = None
    pere_id: uuid.UUID | None = None
    statut: StatutLapin | None = None
    actif: bool | None = None


class LapinOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    elevage_id: uuid.UUID
    code: str
    nom: str | None
    sexe: str
    race: str | None
    couleur: str | None
    date_naissance: date | None
    mere_id: uuid.UUID | None
    pere_id: uuid.UUID | None
    portee_id: uuid.UUID | None = None
    statut: str
    photo_path: str | None
    actif: bool
    created_at: datetime
    updated_at: datetime

    @computed_field
    @property
    def has_photo(self) -> bool:
        return self.photo_path is not None


class LapinResume(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    nom: str | None
    sexe: str
    race: str | None
    couleur: str | None
    date_naissance: date | None


class LapinAncetreNode(BaseModel):
    lapin: LapinResume
    mere: "LapinAncetreNode | None" = None
    pere: "LapinAncetreNode | None" = None


class LapinGenealogieOut(BaseModel):
    arbre: LapinAncetreNode
    descendants: list[LapinResume]
