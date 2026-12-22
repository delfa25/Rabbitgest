import datetime as dt
import uuid

from pydantic import BaseModel, ConfigDict, Field


class SaillieCreateIn(BaseModel):
    femelle_id: uuid.UUID
    male_id: uuid.UUID
    date_saillie: dt.date


class SaillieUpdateIn(BaseModel):
    femelle_id: uuid.UUID | None = None
    male_id: uuid.UUID | None = None
    date_saillie: dt.date | None = None


class PalpationCreateIn(BaseModel):
    date: dt.date
    positive: bool


class MiseBasCreateIn(BaseModel):
    date: dt.date
    nes: int = Field(ge=0)
    morts: int = Field(default=0, ge=0)
    males: int = Field(default=0, ge=0)
    femelles: int = Field(default=0, ge=0)


class PalpationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    saillie_id: uuid.UUID
    date: dt.date
    positive: bool


class PorteeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    mise_bas_id: uuid.UUID
    date_sevrage: dt.date
    date_vente_prevue: dt.date
    date_prochaine_saillie: dt.date


class MiseBasOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    saillie_id: uuid.UUID
    date: dt.date
    nes: int
    morts: int
    males: int
    femelles: int
    vivants: int
    portee: PorteeOut | None = None


class SaillieOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    elevage_id: uuid.UUID
    femelle_id: uuid.UUID
    male_id: uuid.UUID
    femelle_code: str
    male_code: str
    date_saillie: dt.date
    date_palpation_estimee: dt.date
    mise_bas_estimee: dt.date
    created_at: dt.datetime
    palpation: PalpationOut | None = None
    mise_bas: MiseBasOut | None = None


class RatioOut(BaseModel):
    nb_males: int
    nb_femelles: int
    ratio_femelles_par_male_cible: int
    ratio_actuel: float | None
    ratio_ok: bool
    alerte: str | None


class ReproductionResumeOut(BaseModel):
    total_saillies: int
    palpations_positives: int
    total_mises_bas: int
    taux_fertilite: float
    taux_fertilite_cible: float
    taux_fecondite: float
    taux_fecondite_cible: float
    ratio: RatioOut


class CompatibiliteCoupleOut(BaseModel):
    femelle_id: str
    femelle_code: str
    male_id: str
    male_code: str
    compatible: bool
    taux_consanguinite: float
    niveau: str
    motif: str
    ancetres_communs: list[str]


class ReleveCroisableOut(BaseModel):
    id: str
    code: str
    nom: str | None
    sexe: str
    race: str | None
    couleur: str | None
    statut: str
    date_naissance: dt.date | None
    age_jours: int | None
    date_maturite_repro: dt.date | None
    pret_reproduction: bool
    partenaires_compatibles: list[str]


class RecommandationRenouvellementOut(BaseModel):
    reproducteur_id: str
    code: str
    sexe: str
    race: str | None
    couleur: str | None
    age_mois: int | None
    nb_portees: int
    nb_partenaires_compatibles: int
    priorite: str
    raison: str
    descendants_croisables: list[str]
    conseil_externe: str | None


class ConsanguiniteAnalyseOut(BaseModel):
    couples_actuels: list[CompatibiliteCoupleOut]
    recommandations: list[RecommandationRenouvellementOut]
    releve_croisable: list[ReleveCroisableOut]
