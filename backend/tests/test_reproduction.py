"""Les cas ci-dessous reprennent les lignes réelles du fichier Excel."""
from datetime import date

import pytest

from app.domain.lapin import SexeLapin, StatutLapin
from app.domain.reproduction import (
    StatutFemelle,
    date_mise_bas_estimee,
    date_prochaine_saillie,
    date_sevrage,
    date_vente,
    ratio_ok,
    ration_journaliere_g,
    taux_fecondite,
    taux_fertilite,
    valider_mise_bas,
    valider_saillie,
)


def test_mise_bas_estimee_saillie_m1_a1():
    assert date_mise_bas_estimee(date(2026, 10, 18)) == date(2026, 11, 17)


def test_prochaine_saillie_apres_mise_bas_a1():
    assert date_prochaine_saillie(date(2026, 11, 17)) == date(2026, 12, 29)


@pytest.mark.parametrize(
    ("mise_bas", "sevrage", "vente"),
    [
        (date(2026, 10, 30), date(2026, 12, 4), date(2027, 1, 8)),
        (date(2026, 10, 23), date(2026, 11, 27), date(2027, 1, 1)),
        (date(2026, 11, 17), date(2026, 12, 22), date(2027, 1, 26)),
    ],
)
def test_sevrage_et_vente(mise_bas, sevrage, vente):
    assert date_sevrage(mise_bas) == sevrage
    assert date_vente(mise_bas) == vente


def test_taux():
    assert taux_fertilite(17, 20) == pytest.approx(0.85)
    assert taux_fecondite(8, 10) == pytest.approx(0.80)
    assert taux_fertilite(0, 0) == 0.0


def test_rations():
    assert ration_journaliere_g(StatutFemelle.VIDE) == 100
    assert ration_journaliere_g(StatutFemelle.GESTANTE) == 150
    assert ration_journaliere_g(StatutFemelle.ALLAITANTE) == 250


def test_ratio():
    assert ratio_ok(1, 7)
    assert not ratio_ok(1, 8)
    assert ratio_ok(0, 0)


def test_validation_saillie_et_mise_bas():
    valider_saillie(
        femelle_id="F1",
        femelle_sexe=SexeLapin.FEMELLE,
        femelle_statut=StatutLapin.VIDE,
        femelle_actif=True,
        male_id="M1",
        male_sexe=SexeLapin.MALE,
        male_statut=StatutLapin.REPRODUCTEUR,
        male_actif=True,
    )

    with pytest.raises(ValueError, match="déjà gestante"):
        valider_saillie(
            femelle_id="F1",
            femelle_sexe=SexeLapin.FEMELLE,
            femelle_statut=StatutLapin.GESTANTE,
            femelle_actif=True,
            male_id="M1",
            male_sexe=SexeLapin.MALE,
            male_statut=StatutLapin.REPRODUCTEUR,
            male_actif=True,
        )

    valider_mise_bas(
        date_saillie=date(2026, 10, 18),
        date_mise_bas=date(2026, 11, 17),
        nes=10,
        morts=1,
        males=4,
        femelles=5,
    )

    with pytest.raises(ValueError, match="morts"):
        valider_mise_bas(
            date_saillie=date(2026, 10, 18),
            date_mise_bas=date(2026, 11, 17),
            nes=5,
            morts=6,
            males=0,
            femelles=0,
        )
