"""Calculs de reproduction : fonctions pures, sans base de données ni framework."""
from datetime import date, timedelta
from enum import StrEnum

from app.domain.rules import DEFAULT_RULES, ElevageRules


class StatutFemelle(StrEnum):
    VIDE = "vide"
    GESTANTE = "gestante"
    ALLAITANTE = "allaitante"


def date_mise_bas_estimee(saillie: date, rules: ElevageRules = DEFAULT_RULES) -> date:
    return saillie + timedelta(days=rules.gestation_moyenne_jours)


def date_sevrage(mise_bas: date, rules: ElevageRules = DEFAULT_RULES) -> date:
    return mise_bas + timedelta(days=rules.sevrage_jours)


def date_vente(mise_bas: date, rules: ElevageRules = DEFAULT_RULES) -> date:
    """Vente à 10 semaines minimum, comptées depuis la naissance."""
    return mise_bas + timedelta(weeks=rules.vente_min_semaines)


def date_prochaine_saillie(mise_bas: date, rules: ElevageRules = DEFAULT_RULES) -> date:
    return mise_bas + timedelta(days=rules.cycle_jours)


def taux_fertilite(palpations_positives: int, saillies: int) -> float:
    """Palpations positives / femelles saillies."""
    return palpations_positives / saillies if saillies else 0.0


def taux_fecondite(mises_bas: int, palpations_positives: int) -> float:
    """Mises bas effectives / palpations positives."""
    return mises_bas / palpations_positives if palpations_positives else 0.0


def taux_mortalite(morts: int, nes: int) -> float:
    return morts / nes if nes else 0.0


def ration_journaliere_g(statut: StatutFemelle, rules: ElevageRules = DEFAULT_RULES) -> int:
    return {
        StatutFemelle.VIDE: rules.ration_vide_g,
        StatutFemelle.GESTANTE: rules.ration_gestante_g,
        StatutFemelle.ALLAITANTE: rules.ration_allaitante_g,
    }[statut]


def ratio_ok(nb_males: int, nb_femelles: int, rules: ElevageRules = DEFAULT_RULES) -> bool:
    """Vrai si l'on a au moins 1 mâle pour 7 femelles au plus."""
    if nb_males == 0:
        return nb_femelles == 0
    return nb_femelles / nb_males <= rules.ratio_femelles_par_male
