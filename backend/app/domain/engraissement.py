"""Règles métier pures pour le sevrage, les pesées, le rationnement et les ventes."""
from datetime import date

from app.domain.lapin import StatutLapin
from app.domain.reproduction import date_vente
from app.domain.rules import DEFAULT_RULES, ElevageRules


def valider_sevrage(
    *,
    date_mise_bas: date,
    date_sevrage_effective: date,
    vivants_naissance: int,
    morts_maternite: int,
) -> int:
    """Valide le sevrage et retourne l'effectif sevré."""
    if date_sevrage_effective < date_mise_bas:
        raise ValueError("La date de sevrage ne peut pas précéder la mise bas")
    if morts_maternite < 0 or morts_maternite > vivants_naissance:
        raise ValueError("Les pertes en maternité dépassent les lapereaux vivants à la naissance")
    return vivants_naissance - morts_maternite


def effectif_disponible_vente(
    *,
    vivants_naissance: int,
    morts_maternite: int,
    morts_engraissement: int,
    deja_vendus: int,
) -> int:
    return max(0, vivants_naissance - morts_maternite - morts_engraissement - deja_vendus)


def valider_vente(
    *,
    date_mise_bas: date,
    date_vente_effective: date,
    quantite: int,
    disponibles: int,
    prix: float,
    rules: ElevageRules = DEFAULT_RULES,
) -> None:
    """Vérifie le commandement n°10 (âge ≥ 10 semaines) et le stock disponible."""
    date_min = date_vente(date_mise_bas, rules)
    if date_vente_effective < date_min:
        raise ValueError(
            f"Vente impossible avant {rules.vente_min_semaines} semaines "
            f"(à partir du {date_min.isoformat()})"
        )
    if quantite <= 0:
        raise ValueError("La quantité vendue doit être positive")
    if quantite > disponibles:
        raise ValueError(f"Stock insuffisant : {disponibles} lapin(s) disponible(s)")
    if prix < 0:
        raise ValueError("Le prix ne peut pas être négatif")


def ration_statut_adulte_g(statut: StatutLapin, rules: ElevageRules = DEFAULT_RULES) -> int:
    if statut == StatutLapin.GESTANTE:
        return rules.ration_gestante_g
    if statut == StatutLapin.ALLAITANTE:
        return rules.ration_allaitante_g
    if statut in {StatutLapin.VIDE, StatutLapin.REPRODUCTEUR}:
        return rules.ration_vide_g
    return 0


def ration_engraissement_g(
    age_jours: int,
    rules: ElevageRules = DEFAULT_RULES,
    effectif: int = 4,
) -> int:
    """Calcule la ration quotidienne en engraissement.

    Les valeurs par défaut (400 → 480 g/jour) correspondent à un lot de 4 lapereaux
    (soit 100 à 120 g par lapereau) et sont proportionnelles à l'effectif.
    """
    if age_jours < rules.sevrage_jours or effectif <= 0:
        return 0
    vente_jours = rules.vente_min_semaines * 7
    if age_jours >= vente_jours or vente_jours <= rules.sevrage_jours:
        base_pour_4 = float(rules.ration_engraissement_max_g)
    else:
        ratio = (age_jours - rules.sevrage_jours) / (vente_jours - rules.sevrage_jours)
        delta = rules.ration_engraissement_max_g - rules.ration_engraissement_min_g
        base_pour_4 = rules.ration_engraissement_min_g + ratio * delta
    return round(base_pour_4 * effectif / 4)
