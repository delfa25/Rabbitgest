from datetime import date

from pydantic import BaseModel


class KpiOut(BaseModel):
    taux_fertilite: float
    taux_fertilite_cible: float
    taux_fecondite: float
    taux_fecondite_cible: float
    taille_portee_moyenne: float
    portee_min_rentable: int
    taux_mortalite_maternite: float
    mortalite_maternite_max: float
    taux_mortalite_engraissement: float
    mortalite_engraissement_max: float
    cycle_moyen_jours: float | None
    cycle_cible_jours: int


class RentabiliteOut(BaseModel):
    total_depenses: float
    total_ventes: float
    lapins_vendus: int
    cout_par_lapin_vendu: float | None
    marge_nette: float


class AlerteOut(BaseModel):
    type_alerte: str
    titre: str
    echeance: date
    jours_restants: int
    en_retard: bool
    cible_id: str
    femelle_code: str


class DashboardOut(BaseModel):
    date_reference: date
    nb_lapins_actifs: int
    nb_femelles_reproductrices: int
    nb_males_reproducteurs: int
    ratio_ok: bool
    kpis: KpiOut
    rentabilite: RentabiliteOut | None
    alertes: list[AlerteOut]
