"""Règles métier pures liées aux lapins (sans base de données ni framework)."""
from datetime import date
from enum import StrEnum


class SexeLapin(StrEnum):
    MALE = "male"
    FEMELLE = "femelle"
    INCONNU = "inconnu"


class StatutLapin(StrEnum):
    VIDE = "vide"
    GESTANTE = "gestante"
    ALLAITANTE = "allaitante"
    REPRODUCTEUR = "reproducteur"
    ENGRAISSEMENT = "engraissement"
    VENDU = "vendu"
    DECEDE = "decede"


_STATUTS_FEMELLE_UNIQUEMENT = {StatutLapin.GESTANTE, StatutLapin.ALLAITANTE}
_STATUTS_REPRO_SEXE_REQUIS = {
    StatutLapin.GESTANTE,
    StatutLapin.ALLAITANTE,
    StatutLapin.REPRODUCTEUR,
}


def statut_par_defaut(sexe: SexeLapin) -> StatutLapin:
    if sexe == SexeLapin.MALE:
        return StatutLapin.REPRODUCTEUR
    if sexe == SexeLapin.INCONNU:
        return StatutLapin.ENGRAISSEMENT
    return StatutLapin.VIDE


def valider_coherence_statut(sexe: SexeLapin, statut: StatutLapin) -> None:
    """Lève ValueError si le statut est incompatible avec le sexe du lapin."""
    if sexe == SexeLapin.MALE and statut in _STATUTS_FEMELLE_UNIQUEMENT:
        raise ValueError(f"Un mâle ne peut pas avoir le statut '{statut.value}'")
    if sexe == SexeLapin.INCONNU and statut in _STATUTS_REPRO_SEXE_REQUIS:
        raise ValueError(
            "Veuillez préciser le sexe (mâle ou femelle) avant de passer ce lapin en reproducteur"
        )


def valider_filiation(
    *,
    lapin_id: object | None,
    date_naissance: date | None,
    mere_id: object | None,
    mere_sexe: SexeLapin | None,
    mere_naissance: date | None,
    pere_id: object | None,
    pere_sexe: SexeLapin | None,
    pere_naissance: date | None,
) -> None:
    """Vérifie la cohérence biologique de la mère et du père d'un lapin."""
    if mere_id is not None:
        if lapin_id is not None and mere_id == lapin_id:
            raise ValueError("Un lapin ne peut pas être sa propre mère")
        if mere_sexe != SexeLapin.FEMELLE:
            raise ValueError("La mère doit être de sexe femelle")
        if date_naissance and mere_naissance and mere_naissance >= date_naissance:
            raise ValueError("La mère doit être née avant le lapin")

    if pere_id is not None:
        if lapin_id is not None and pere_id == lapin_id:
            raise ValueError("Un lapin ne peut pas être son propre père")
        if pere_sexe != SexeLapin.MALE:
            raise ValueError("Le père doit être de sexe mâle")
        if date_naissance and pere_naissance and pere_naissance >= date_naissance:
            raise ValueError("Le père doit être né avant le lapin")

    if mere_id is not None and pere_id is not None and mere_id == pere_id:
        raise ValueError("La mère et le père ne peuvent pas être le même lapin")
