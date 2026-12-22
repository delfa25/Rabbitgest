from datetime import date

import pytest

from app.domain.dashboard import (
    calculer_cout_par_lapin_vendu,
    duree_cycle_moyenne_jours,
    evaluer_kpis,
    generer_alertes_portee,
    generer_alertes_saillie,
    intervalle_moyen_achats_jours,
)


def test_intervalle_achats_et_cycle():
    assert intervalle_moyen_achats_jours([]) is None
    assert intervalle_moyen_achats_jours([date(2026, 10, 1)]) is None
    assert (
        intervalle_moyen_achats_jours(
            [date(2026, 10, 1), date(2026, 10, 16), date(2026, 10, 26)]
        )
        == 12.5
    )

    assert (
        duree_cycle_moyenne_jours(
            {
                "F1": [date(2026, 10, 1), date(2026, 11, 12)],  # 42 j
                "F2": [date(2026, 10, 1), date(2026, 11, 14)],  # 44 j
                "F3": [date(2026, 10, 5)],
            }
        )
        == 43.0
    )


def test_rentabilite_cout_par_lapin():
    assert calculer_cout_par_lapin_vendu(150.0, 0) is None
    assert calculer_cout_par_lapin_vendu(150.0, 12) == 12.5


def test_generation_alertes_saillie_et_portee():
    # Saillie du 18/10 -> palpation J+12 (30/10), boîte à nid (14/11), mise bas (17/11)
    alertes_palp = generer_alertes_saillie(
        saillie_id="S1",
        femelle_code="A1",
        date_saillie=date(2026, 10, 18),
        mise_bas_estimee=date(2026, 11, 17),
        a_palpation=False,
        palpation_positive=None,
        a_mise_bas=False,
        today=date(2026, 10, 28),
    )
    assert [a.type_alerte for a in alertes_palp] == ["palpation"]
    assert alertes_palp[0].jours_restants == 2

    alertes_nid_mb = generer_alertes_saillie(
        saillie_id="S1",
        femelle_code="A1",
        date_saillie=date(2026, 10, 18),
        mise_bas_estimee=date(2026, 11, 17),
        a_palpation=True,
        palpation_positive=True,
        a_mise_bas=False,
        today=date(2026, 11, 15),
    )
    assert [a.type_alerte for a in alertes_nid_mb] == ["boite_a_nid", "mise_bas"]
    assert alertes_nid_mb[0].en_retard is True  # boîte à nid prévue le 14/11
    assert alertes_nid_mb[1].en_retard is False

    # Palpation négative -> aucune alerte
    assert (
        generer_alertes_saillie(
            saillie_id="S1",
            femelle_code="A1",
            date_saillie=date(2026, 10, 18),
            mise_bas_estimee=date(2026, 11, 17),
            a_palpation=True,
            palpation_positive=False,
            a_mise_bas=False,
            today=date(2026, 11, 16),
        )
        == []
    )

    alertes_portee = generer_alertes_portee(
        portee_id="P1",
        femelle_code="A1",
        date_sevrage_prevue=date(2026, 12, 4),
        sevrage_effectif=False,
        date_vente_prevue=date(2027, 1, 8),
        disponibles=8,
        today=date(2026, 12, 2),
    )
    assert [a.type_alerte for a in alertes_portee] == ["sevrage"]


def test_evaluer_kpis():
    kpis = evaluer_kpis(
        total_saillies=10,
        palpations_positives=9,
        total_mises_bas=8,
        total_nes=72,
        total_vivants_naissance=70,
        total_morts_maternite=7,
        total_sevres=63,
        total_morts_engraissement=3,
        saillies_par_femelle={"F1": [date(2026, 10, 1), date(2026, 11, 12)]},
    )
    assert kpis["taux_fertilite"] == pytest.approx(0.9)
    assert kpis["taux_fecondite"] == pytest.approx(8 / 9, rel=1e-3)
    assert kpis["taille_portee_moyenne"] == 9.0
    assert kpis["taux_mortalite_maternite"] == 0.1
    assert kpis["cycle_moyen_jours"] == 42.0
