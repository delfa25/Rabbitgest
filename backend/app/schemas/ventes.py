import datetime as dt
import uuid
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class VenteCreateIn(BaseModel):
    portee_id: uuid.UUID
    date: dt.date
    quantite: int = Field(gt=0)
    prix: Decimal = Field(ge=0)


class VenteUpdateIn(BaseModel):
    date: dt.date | None = None
    quantite: int | None = Field(default=None, gt=0)
    prix: Decimal | None = Field(default=None, ge=0)


class VenteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    elevage_id: uuid.UUID
    portee_id: uuid.UUID
    femelle_code: str
    date: dt.date
    quantite: int
    prix: float
    created_at: dt.datetime
