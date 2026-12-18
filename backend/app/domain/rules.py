"""Les 10 commandements de la cuniculture, sous forme de paramètres.

Valeurs par défaut issues du fichier Suivie_lapin.xlsx. En phase 4 elles seront
stockées en base (table `parametre`) et modifiables par élevage.
"""
from dataclasses import dataclass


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
