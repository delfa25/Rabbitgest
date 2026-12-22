"""Calculs de reproduction : fonctions pures, sans base de données ni framework."""
from datetime import date, timedelta
from enum import StrEnum

from app.domain.lapin import SexeLapin, StatutLapin
from app.domain.rules import DEFAULT_RULES, ElevageRules


class StatutFemelle(StrEnum):
    VIDE = "vide"
    GESTANTE = "gestante"
    ALLAITANTE = "allaitante"


def valider_saillie(
    *,
    femelle_id: object,
    femelle_sexe: SexeLapin,
    femelle_statut: StatutLapin,
    femelle_actif: bool,
    male_id: object,
    male_sexe: SexeLapin,
    male_statut: StatutLapin,
    male_actif: bool,
) -> None:
    """Vérifie la compatibilité biologique d'une saillie avant enregistrement."""
    if femelle_id == male_id:
        raise ValueError("Un lapin ne peut pas s'accoupler avec lui-même")
    if femelle_sexe != SexeLapin.FEMELLE:
        raise ValueError("Le reproducteur femelle doit être de sexe femelle")
    if male_sexe != SexeLapin.MALE:
        raise ValueError("Le reproducteur mâle doit être de sexe mâle")
    if not femelle_actif or femelle_statut in {StatutLapin.VENDU, StatutLapin.DECEDE}:
        raise ValueError("La femelle n'est pas active pour la reproduction")
    if not male_actif or male_statut in {StatutLapin.VENDU, StatutLapin.DECEDE}:
        raise ValueError("Le mâle n'est pas actif pour la reproduction")
    if femelle_statut == StatutLapin.GESTANTE:
        raise ValueError("La femelle est déjà gestante")


def valider_mise_bas(
    *,
    date_saillie: date,
    date_mise_bas: date,
    nes: int,
    morts: int,
    males: int,
    femelles: int,
) -> None:
    """Vérifie la cohérence des dates et effectifs d'une mise bas."""
    if date_mise_bas < date_saillie:
        raise ValueError("La date de mise bas ne peut pas précéder la saillie")
    if nes < 0 or morts < 0 or males < 0 or femelles < 0:
        raise ValueError("Les effectifs d'une portée ne peuvent pas être négatifs")
    if morts > nes:
        raise ValueError("Le nombre de morts ne peut pas dépasser le total de nés")
    if males + femelles > nes:
        raise ValueError("La somme mâles + femelles ne peut pas dépasser le total de nés")


PALPATION_JOURS = 12


def date_palpation_estimee(saillie: date) -> date:
    """Palpation de contrôle recommandée 12 jours après la saillie."""
    return saillie + timedelta(days=PALPATION_JOURS)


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
