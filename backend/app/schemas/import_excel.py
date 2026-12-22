from pydantic import BaseModel


class ImportAvertissementOut(BaseModel):
    feuille: str
    ligne: int
    message: str


class ImportReportOut(BaseModel):
    lapins_crees: int
    lapereaux_crees: int = 0
    saillies_crees: int
    palpations_crees: int
    mises_bas_crees: int
    depenses_crees: int
    lignes_ignorees: int
    avertissements: list[ImportAvertissementOut]
