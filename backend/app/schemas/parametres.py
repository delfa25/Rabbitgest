from pydantic import BaseModel


class ParametresUpdateIn(BaseModel):
    parametres: dict[str, int | float]


class ParametresOut(BaseModel):
    regles: dict[str, int | float]
    surcharges: dict[str, int | float]
