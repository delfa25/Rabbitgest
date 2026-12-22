"""Les 10 commandements de la cuniculture, sous forme de paramètres.

Valeurs par défaut issues du fichier Suivie_lapin.xlsx. En phase 4 elles seront
stockées en base (table `parametre`) et modifiables par élevage.
"""
from dataclasses import dataclass, fields


@dataclass(frozen=True)
class ElevageRules:
    ratio_femelles_par_male: int = 7            # 1. Sexe ratio 7 F pour 1 M
    gestation_min_jours: int = 28               # 2. Durée de gestation 28 à 32 j
    gestation_max_jours: int = 32
    gestation_moyenne_jours: int = 30           # valeur utilisée dans le fichier Excel
    taux_fertilite_cible: float = 0.85          # 3.
    taux_fecondite_cible: float = 0.80          # 4.
    sevrage_jours: int = 35                     # 5. Sevrage à 35 j (début engraissement)
    portee_min_rentable: int = 8                # 6.
    cycle_jours: int = 42                       # 7. Cycle de 6 semaines
    mortalite_maternite_max: float = 0.10       # 8. 0 à 35 j
    mortalite_engraissement_max: float = 0.05   # 8.
    ration_vide_g: int = 100                    # 9. Rationnement
    ration_gestante_g: int = 150
    ration_allaitante_g: int = 250
    ration_engraissement_min_g: int = 400
    ration_engraissement_max_g: int = 480
    vente_min_semaines: int = 10                # 10. Vente minimum 10 semaines
    reproduction_min_mois: int = 5              # 10. Reproduction à 5-6 mois
    reproduction_max_mois: int = 6


DEFAULT_RULES = ElevageRules()

_RULE_TYPES: dict[str, type[int] | type[float]] = {
    f.name: float if f.type in (float, "float") else int for f in fields(ElevageRules)
}
_TAUX_KEYS = {
    "taux_fertilite_cible",
    "taux_fecondite_cible",
    "mortalite_maternite_max",
    "mortalite_engraissement_max",
}


def valid_rule_keys() -> tuple[str, ...]:
    return tuple(_RULE_TYPES.keys())


def build_rules_from_overrides(overrides: dict[str, str | int | float]) -> ElevageRules:
    """Construit un ElevageRules validé en fusionnant DEFAULT_RULES et les surcharges."""
    parsed: dict[str, int | float] = {}
    for key, raw_val in overrides.items():
        if key not in _RULE_TYPES:
            raise ValueError(f"Paramètre inconnu : '{key}'")
        target_type = _RULE_TYPES[key]
        try:
            val = target_type(raw_val)
        except (TypeError, ValueError):
            raise ValueError(f"Valeur invalide pour '{key}'") from None
        if val <= 0:
            raise ValueError(f"Le paramètre '{key}' doit être strictement positif")
        if key in _TAUX_KEYS and val > 1.0:
            raise ValueError(f"Le taux '{key}' doit être compris entre 0 et 1")
        parsed[key] = val

    rules = ElevageRules(**parsed)
    if not (
        rules.gestation_min_jours <= rules.gestation_moyenne_jours <= rules.gestation_max_jours
    ):
        raise ValueError("La gestation moyenne doit être comprise entre min et max")
    if rules.ration_engraissement_min_g > rules.ration_engraissement_max_g:
        raise ValueError("La ration min d'engraissement ne peut pas dépasser le max")
    if rules.reproduction_min_mois > rules.reproduction_max_mois:
        raise ValueError("L'âge min de reproduction ne peut pas dépasser le max")
    return rules
