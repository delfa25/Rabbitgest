from pydantic import BaseModel


class AnomalieCoherenceOut(BaseModel):
    feuille: str
    reference: str
    severite: str
    message: str


class CoherenceReportOut(BaseModel):
    total_anomalies: int
    erreurs: int
    avertissements: int
    anomalies: list[AnomalieCoherenceOut]
