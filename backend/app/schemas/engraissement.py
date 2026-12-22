import datetime as dt
import uuid

from pydantic import BaseModel, ConfigDict, Field


class SevrageIn(BaseModel):
    date: dt.date
    morts_maternite: int = Field(default=0, ge=0)


class PorteeUpdateIn(BaseModel):
    sevrage_effectif_date: dt.date | None = None
    morts_maternite: int | None = Field(default=None, ge=0)
    morts_engraissement: int | None = Field(default=None, ge=0)


class MortaliteEngraissementIn(BaseModel):
    morts_engraissement: int = Field(ge=0)


class PeseeCreateIn(BaseModel):
    date: dt.date
    poids_moyen_g: int = Field(gt=0, le=15000)


class PeseeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    portee_id: uuid.UUID
    date: dt.date
    poids_moyen_g: int
    created_at: dt.datetime


class LapereauPorteeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    nom: str | None
    sexe: str
    race: str | None = None
    couleur: str | None = None
    statut: str
    date_naissance: dt.date | None
    portee_id: uuid.UUID | None = None
    actif: bool


class GenererLapereauxIn(BaseModel):
    nb_males: int = Field(default=0, ge=0, le=50)
    nb_femelles: int = Field(default=0, ge=0, le=50)
    prefixe_code: str | None = Field(default=None, max_length=30)
    race: str | None = Field(default=None, max_length=100)
    couleur: str | None = Field(default=None, max_length=100)


class PorteeDetailOut(BaseModel):
    id: uuid.UUID
    mise_bas_id: uuid.UUID
    femelle_code: str
    male_code: str
    date_mise_bas: dt.date
    date_sevrage_prevue: dt.date
    date_vente_prevue: dt.date
    sevrage_effectif_date: dt.date | None
    nes: int
    males_naissance: int
    femelles_naissance: int
    morts_naissance: int
    morts_maternite: int
    morts_engraissement: int
    effectif_sevre: int | None
    vendus: int
    disponibles: int
    taux_mortalite_maternite: float
    taux_mortalite_engraissement: float
    alerte_mortalite: bool
    pesees: list[PeseeOut]
    lapereaux: list[LapereauPorteeOut] = Field(default_factory=list)


class RationLigneOut(BaseModel):
    categorie: str
    effectif: int
    ration_unitaire_g: int
    total_g: int


class RationnementOut(BaseModel):
    date_calcul: dt.date
    lignes: list[RationLigneOut]
    total_g_par_jour: int
    total_kg_par_jour: float
