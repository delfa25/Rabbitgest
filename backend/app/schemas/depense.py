import datetime as dt
import uuid
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.domain.dashboard import TypeDepense


class DepenseCreateIn(BaseModel):
    libelle: str = Field(min_length=1, max_length=150)
    type: TypeDepense
    montant: Decimal = Field(gt=0)
    date: dt.date


class DepenseUpdateIn(BaseModel):
    libelle: str | None = Field(default=None, min_length=1, max_length=150)
    type: TypeDepense | None = None
    montant: Decimal | None = Field(default=None, gt=0)
    date: dt.date | None = None


class DepenseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    elevage_id: uuid.UUID
    libelle: str
    type: str
    montant: float
    date: dt.date
    created_at: dt.datetime


class DepenseStatsTypeOut(BaseModel):
    type: TypeDepense
    nombre: int
    total: float
    intervalle_moyen_jours: float | None


class DepensesResumeOut(BaseModel):
    total_depenses: float
    nombre_depenses: int
    intervalle_moyen_global_jours: float | None
    par_type: list[DepenseStatsTypeOut]
