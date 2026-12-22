from datetime import date

import pytest

from app.domain.lapin import (
    SexeLapin,
    StatutLapin,
    statut_par_defaut,
    valider_coherence_statut,
    valider_filiation,
)


def test_statut_par_defaut():
    assert statut_par_defaut(SexeLapin.FEMELLE) == StatutLapin.VIDE
    assert statut_par_defaut(SexeLapin.MALE) == StatutLapin.REPRODUCTEUR


def test_male_ne_peut_pas_etre_gestante_ou_allaitante():
    valider_coherence_statut(SexeLapin.FEMELLE, StatutLapin.GESTANTE)
    valider_coherence_statut(SexeLapin.MALE, StatutLapin.REPRODUCTEUR)

    with pytest.raises(ValueError, match="mâle"):
        valider_coherence_statut(SexeLapin.MALE, StatutLapin.GESTANTE)
    with pytest.raises(ValueError, match="mâle"):
        valider_coherence_statut(SexeLapin.MALE, StatutLapin.ALLAITANTE)


def test_filiation_valide_et_incoherences():
    valider_filiation(
        lapin_id="L1",
        date_naissance=date(2026, 10, 30),
        mere_id="M1",
        mere_sexe=SexeLapin.FEMELLE,
        mere_naissance=date(2026, 1, 10),
        pere_id="P1",
        pere_sexe=SexeLapin.MALE,
        pere_naissance=date(2026, 1, 5),
    )

    with pytest.raises(ValueError, match="propre mère"):
        valider_filiation(
            lapin_id="L1",
            date_naissance=None,
            mere_id="L1",
            mere_sexe=SexeLapin.FEMELLE,
            mere_naissance=None,
            pere_id=None,
            pere_sexe=None,
            pere_naissance=None,
        )

    with pytest.raises(ValueError, match="sexe femelle"):
        valider_filiation(
            lapin_id="L1",
            date_naissance=None,
            mere_id="M1",
            mere_sexe=SexeLapin.MALE,
            mere_naissance=None,
            pere_id=None,
            pere_sexe=None,
            pere_naissance=None,
        )

    with pytest.raises(ValueError, match="née avant"):
        valider_filiation(
            lapin_id="L1",
            date_naissance=date(2026, 5, 1),
            mere_id="M1",
            mere_sexe=SexeLapin.FEMELLE,
            mere_naissance=date(2026, 6, 1),
            pere_id=None,
            pere_sexe=None,
            pere_naissance=None,
        )

    with pytest.raises(ValueError, match="sexe mâle"):
        valider_filiation(
            lapin_id="L1",
            date_naissance=None,
            mere_id=None,
            mere_sexe=None,
            mere_naissance=None,
            pere_id="P1",
            pere_sexe=SexeLapin.FEMELLE,
            pere_naissance=None,
        )
