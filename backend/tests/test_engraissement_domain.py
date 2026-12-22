from datetime import date

import pytest

from app.domain.engraissement import (
    effectif_disponible_vente,
    ration_engraissement_g,
    ration_statut_adulte_g,
    valider_sevrage,
    valider_vente,
)
from app.domain.lapin import StatutLapin
from app.domain.rules import DEFAULT_RULES, build_rules_from_overrides


def test_sevrage_et_stock_disponible():
    sevre = valider_sevrage(
        date_mise_bas=date(2026, 10, 30),
        date_sevrage_effective=date(2026, 12, 4),
        vivants_naissance=9,
        morts_maternite=1,
    )
    assert sevre == 8
    assert (
        effectif_disponible_vente(
            vivants_naissance=9,
            morts_maternite=1,
            morts_engraissement=1,
            deja_vendus=3,
        )
        == 4
    )

    with pytest.raises(ValueError, match="précéder"):
        valider_sevrage(
            date_mise_bas=date(2026, 10, 30),
            date_sevrage_effective=date(2026, 10, 29),
            vivants_naissance=9,
            morts_maternite=0,
        )


def test_vente_minimum_10_semaines_et_stock():
    # Mise bas 30/10/2026 -> vente autorisée à partir du 08/01/2027
    valider_vente(
        date_mise_bas=date(2026, 10, 30),
        date_vente_effective=date(2027, 1, 8),
        quantite=5,
        disponibles=8,
        prix=45.0,
    )

    with pytest.raises(ValueError, match="10 semaines"):
        valider_vente(
            date_mise_bas=date(2026, 10, 30),
            date_vente_effective=date(2027, 1, 7),
            quantite=5,
            disponibles=8,
            prix=45.0,
        )

    with pytest.raises(ValueError, match="Stock insuffisant"):
        valider_vente(
            date_mise_bas=date(2026, 10, 30),
            date_vente_effective=date(2027, 1, 10),
            quantite=9,
            disponibles=8,
            prix=45.0,
        )


def test_rationnement_par_statut_et_engraissement():
    assert ration_statut_adulte_g(StatutLapin.VIDE) == 100
    assert ration_statut_adulte_g(StatutLapin.GESTANTE) == 150
    assert ration_statut_adulte_g(StatutLapin.ALLAITANTE) == 250
    assert ration_engraissement_g(20) == 0
    assert ration_engraissement_g(35) == 400
    assert ration_engraissement_g(70) == 480
    assert ration_engraissement_g(52) == 439
    # Proportionnel à l'effectif (400-480g = base pour 4 lapereaux)
    assert ration_engraissement_g(35, effectif=8) == 800
    assert ration_engraissement_g(70, effectif=1) == 120
    assert ration_engraissement_g(35, effectif=0) == 0


def test_surcharges_10_commandements():
    custom = build_rules_from_overrides({"sevrage_jours": "40", "taux_fertilite_cible": "0.9"})
    assert custom.sevrage_jours == 40
    assert custom.taux_fertilite_cible == pytest.approx(0.9)
    assert custom.cycle_jours == DEFAULT_RULES.cycle_jours

    with pytest.raises(ValueError, match="inconnu"):
        build_rules_from_overrides({"cle_bidon": "10"})

    with pytest.raises(ValueError, match="compris entre 0 et 1"):
        build_rules_from_overrides({"taux_fertilite_cible": "1.5"})
