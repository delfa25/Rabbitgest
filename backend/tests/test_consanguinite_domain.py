from datetime import date

from app.domain.consanguinite import (
    LapinPedigree,
    analyser_compatibilite,
    analyser_renouvellement,
)
from app.domain.lapin import SexeLapin, StatutLapin


def _lap(
    id_: str,
    code: str,
    sexe: SexeLapin,
    *,
    mere_id: str | None = None,
    pere_id: str | None = None,
    statut: StatutLapin = StatutLapin.VIDE,
    date_naissance: date | None = date(2025, 1, 1),
) -> LapinPedigree:
    return LapinPedigree(
        id=id_,
        code=code,
        nom=None,
        sexe=sexe,
        race="Hyla",
        couleur=None,
        date_naissance=date_naissance,
        mere_id=mere_id,
        pere_id=pere_id,
        statut=statut,
        actif=True,
    )


def test_compatibilite_et_consanguinite_cheptel_hyla_papillon():
    # Cheptel initial non apparenté : 1 mâle Hyla + 3 femelles
    m1 = _lap("m1", "HYLA-M1", SexeLapin.MALE, statut=StatutLapin.REPRODUCTEUR)
    f1 = _lap("f1", "HYLA-F1", SexeLapin.FEMELLE, statut=StatutLapin.VIDE)
    f2 = _lap("f2", "PAP-NOIR", SexeLapin.FEMELLE, statut=StatutLapin.VIDE)
    f3 = _lap("f3", "PAP-MARRON", SexeLapin.FEMELLE, statut=StatutLapin.VIDE)

    # Descendants issus de F1 x M1 et F2 x M1
    fils_f1 = _lap(
        "d_m1",
        "FILS-F1",
        SexeLapin.MALE,
        mere_id="f1",
        pere_id="m1",
        statut=StatutLapin.ENGRAISSEMENT,
        date_naissance=date(2026, 6, 1),
    )
    fille_f1 = _lap(
        "d_f1",
        "FILLE-F1",
        SexeLapin.FEMELLE,
        mere_id="f1",
        pere_id="m1",
        statut=StatutLapin.ENGRAISSEMENT,
        date_naissance=date(2026, 6, 1),
    )
    fille_f2 = _lap(
        "d_f2",
        "FILLE-F2",
        SexeLapin.FEMELLE,
        mere_id="f2",
        pere_id="m1",
        statut=StatutLapin.ENGRAISSEMENT,
        date_naissance=date(2026, 6, 10),
    )

    lapins = [m1, f1, f2, f3, fils_f1, fille_f1, fille_f2]
    by_id = {lap.id: lap for lap in lapins}

    # Couples fondateurs : 0% consanguinité
    assert analyser_compatibilite(f1, m1, by_id).compatible is True
    assert analyser_compatibilite(f2, m1, by_id).taux_consanguinite == 0.0

    # Père x Fille : 25% consanguin
    pere_fille = analyser_compatibilite(fille_f1, m1, by_id)
    assert pere_fille.compatible is False
    assert pere_fille.niveau == "consanguin"
    assert pere_fille.taux_consanguinite == 0.25

    # Frère x Soeur : 25% consanguin
    frere_soeur = analyser_compatibilite(fille_f1, fils_f1, by_id)
    assert frere_soeur.compatible is False
    assert frere_soeur.taux_consanguinite == 0.25

    # Demi-soeur x Demi-frère (même père M1) : 12.5%
    demi = analyser_compatibilite(fille_f2, fils_f1, by_id)
    assert demi.compatible is False
    assert demi.taux_consanguinite == 0.125

    # Fils de F1 x M1 est croisable sans consanguinité avec F2 et F3 !
    assert analyser_compatibilite(f2, fils_f1, by_id).compatible is True
    assert analyser_compatibilite(f3, fils_f1, by_id).compatible is True

    analyse = analyser_renouvellement(lapins, {"m1": 3, "f1": 1}, today=date(2026, 12, 20))
    releve_by_code = {r.code: r for r in analyse.releve_croisable}
    assert releve_by_code["FILS-F1"].pret_reproduction is True
    assert releve_by_code["FILS-F1"].partenaires_compatibles == ("PAP-NOIR", "PAP-MARRON")
    assert releve_by_code["FILLE-F1"].partenaires_compatibles == ()

    rec_m1 = next(r for r in analyse.recommandations if r.code == "HYLA-M1")
    assert rec_m1.priorite == "anticiper"
    assert any("FILS-F1" in d for d in rec_m1.descendants_croisables)
