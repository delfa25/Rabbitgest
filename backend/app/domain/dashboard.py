"""Calculs métier purs pour les dépenses, KPI, rentabilité et alertes."""
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum

from app.domain.reproduction import (
    PALPATION_JOURS,
    taux_fecondite,
    taux_fertilite,
    taux_mortalite,
)
from app.domain.rules import DEFAULT_RULES, ElevageRules

BOITE_A_NID_AVANT_MB_JOURS = 3
FENETRE_ALERTE_JOURS = 3


class TypeDepense(StrEnum):
    ALIMENTATION = "alimentation"
    SOINS = "soins"
    MATERIEL = "materiel"
    AUTRE = "autre"


@dataclass(frozen=True)
class AlerteMetier:
    type_alerte: str  # palpation | boite_a_nid | mise_bas | sevrage | vente
    titre: str
    echeance: date
    jours_restants: int
    en_retard: bool
    cible_id: str
    femelle_code: str


def intervalle_moyen_achats_jours(dates: list[date]) -> float | None:
    """Calcule l'intervalle moyen en jours entre des achats triés chronologiquement."""
    if len(dates) < 2:
        return None
    ordered = sorted(dates)
    ecarts = [(ordered[i] - ordered[i - 1]).days for i in range(1, len(ordered))]
    return round(sum(ecarts) / len(ecarts), 1)


def duree_cycle_moyenne_jours(saillies_par_femelle: dict[object, list[date]]) -> float | None:
    """Calcule l'intervalle moyen entre deux saillies successives d'une même femelle."""
    ecarts: list[int] = []
    for dates in saillies_par_femelle.values():
        if len(dates) < 2:
            continue
        ordered = sorted(dates)
        for i in range(1, len(ordered)):
            ecarts.append((ordered[i] - ordered[i - 1]).days)
    if not ecarts:
        return None
    return round(sum(ecarts) / len(ecarts), 1)


def calculer_cout_par_lapin_vendu(total_depenses: float, lapins_vendus: int) -> float | None:
    if lapins_vendus <= 0:
        return None
    return round(total_depenses / lapins_vendus, 2)


def generer_alertes_saillie(
    *,
    saillie_id: str,
    femelle_code: str,
    date_saillie: date,
    mise_bas_estimee: date,
    a_palpation: bool,
    palpation_positive: bool | None,
    a_mise_bas: bool,
    today: date,
) -> list[AlerteMetier]:
    """Génère les alertes palpation, boîte à nid et mise bas pour une saillie en cours."""
    if a_mise_bas or (a_palpation and palpation_positive is False):
        return []

    alertes: list[AlerteMetier] = []

    if not a_palpation:
        ech_palp = date_saillie + timedelta(days=PALPATION_JOURS)
        jours = (ech_palp - today).days
        if jours <= FENETRE_ALERTE_JOURS:
            alertes.append(
                AlerteMetier(
                    type_alerte="palpation",
                    titre=f"Palpation de {femelle_code}",
                    echeance=ech_palp,
                    jours_restants=jours,
                    en_retard=jours < 0,
                    cible_id=saillie_id,
                    femelle_code=femelle_code,
                )
            )

    ech_nid = mise_bas_estimee - timedelta(days=BOITE_A_NID_AVANT_MB_JOURS)
    jours_nid = (ech_nid - today).days
    if jours_nid <= FENETRE_ALERTE_JOURS:
        alertes.append(
            AlerteMetier(
                type_alerte="boite_a_nid",
                titre=f"Poser boîte à nid ({femelle_code})",
                echeance=ech_nid,
                jours_restants=jours_nid,
                en_retard=jours_nid < 0,
                cible_id=saillie_id,
                femelle_code=femelle_code,
            )
        )

    jours_mb = (mise_bas_estimee - today).days
    if jours_mb <= FENETRE_ALERTE_JOURS:
        alertes.append(
            AlerteMetier(
                type_alerte="mise_bas",
                titre=f"Mise bas attendue ({femelle_code})",
                echeance=mise_bas_estimee,
                jours_restants=jours_mb,
                en_retard=jours_mb < 0,
                cible_id=saillie_id,
                femelle_code=femelle_code,
            )
        )

    return alertes


def generer_alertes_portee(
    *,
    portee_id: str,
    femelle_code: str,
    date_sevrage_prevue: date,
    sevrage_effectif: bool,
    date_vente_prevue: date,
    disponibles: int,
    today: date,
) -> list[AlerteMetier]:
    """Génère les alertes de sevrage et de mise en vente pour une portée."""
    alertes: list[AlerteMetier] = []

    if not sevrage_effectif:
        jours_sev = (date_sevrage_prevue - today).days
        if jours_sev <= FENETRE_ALERTE_JOURS:
            alertes.append(
                AlerteMetier(
                    type_alerte="sevrage",
                    titre=f"Sevrage portée {femelle_code}",
                    echeance=date_sevrage_prevue,
                    jours_restants=jours_sev,
                    en_retard=jours_sev < 0,
                    cible_id=portee_id,
                    femelle_code=femelle_code,
                )
            )

    if disponibles > 0:
        jours_vente = (date_vente_prevue - today).days
        if jours_vente <= FENETRE_ALERTE_JOURS:
            alertes.append(
                AlerteMetier(
                    type_alerte="vente",
                    titre=f"Vente prête ({femelle_code}, {disponibles} dispo)",
                    echeance=date_vente_prevue,
                    jours_restants=jours_vente,
                    en_retard=jours_vente < 0,
                    cible_id=portee_id,
                    femelle_code=femelle_code,
                )
            )

    return alertes


def evaluer_kpis(
    *,
    total_saillies: int,
    palpations_positives: int,
    total_mises_bas: int,
    total_nes: int,
    total_vivants_naissance: int,
    total_morts_maternite: int,
    total_sevres: int,
    total_morts_engraissement: int,
    saillies_par_femelle: dict[object, list[date]],
    rules: ElevageRules = DEFAULT_RULES,
) -> dict:
    """Agrège les indicateurs de l'élevage face aux cibles des 10 commandements."""
    fertilite = round(taux_fertilite(palpations_positives, total_saillies), 4)
    fecondite = round(taux_fecondite(total_mises_bas, palpations_positives), 4)
    taille_moy = round(total_nes / total_mises_bas, 2) if total_mises_bas else 0.0
    mortalite_mat = round(taux_mortalite(total_morts_maternite, total_vivants_naissance), 4)
    mortalite_eng = round(taux_mortalite(total_morts_engraissement, total_sevres), 4)
    cycle_moy = duree_cycle_moyenne_jours(saillies_par_femelle)

    return {
        "taux_fertilite": fertilite,
        "taux_fertilite_cible": rules.taux_fertilite_cible,
        "taux_fecondite": fecondite,
        "taux_fecondite_cible": rules.taux_fecondite_cible,
        "taille_portee_moyenne": taille_moy,
        "portee_min_rentable": rules.portee_min_rentable,
        "taux_mortalite_maternite": mortalite_mat,
        "mortalite_maternite_max": rules.mortalite_maternite_max,
        "taux_mortalite_engraissement": mortalite_eng,
        "mortalite_engraissement_max": rules.mortalite_engraissement_max,
        "cycle_moyen_jours": cycle_moy,
        "cycle_cible_jours": rules.cycle_jours,
    }
