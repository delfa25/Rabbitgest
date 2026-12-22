import uuid
from collections import defaultdict
from datetime import date

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.domain.engraissement import (
    effectif_disponible_vente,
    ration_engraissement_g,
    ration_statut_adulte_g,
    valider_sevrage,
)
from app.domain.lapin import SexeLapin, StatutLapin
from app.domain.reproduction import taux_mortalite
from app.domain.rules import ElevageRules
from app.models import Lapin, MiseBas, Pesee, Portee, Saillie
from app.repositories import engraissement_repo, lapin_repo, reproduction_repo
from app.schemas.engraissement import (
    GenererLapereauxIn,
    LapereauPorteeOut,
    MortaliteEngraissementIn,
    PeseeCreateIn,
    PeseeOut,
    PorteeDetailOut,
    PorteeUpdateIn,
    RationLigneOut,
    RationnementOut,
    SevrageIn,
)
from app.services import parametre_service


def _load_portee_context(
    db: Session, portee_id: uuid.UUID, elevage_id: uuid.UUID
) -> tuple[Portee, MiseBas, Saillie]:
    portee = engraissement_repo.get_portee_by_id(db, portee_id, elevage_id)
    if portee is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Portée introuvable")
    mb = engraissement_repo.get_mise_bas_by_id(db, portee.mise_bas_id, elevage_id)
    if mb is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Mise bas associée introuvable")
    saillie = engraissement_repo.get_saillie_by_id(db, mb.saillie_id, elevage_id)
    if saillie is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Saillie associée introuvable")
    return portee, mb, saillie


def _format_portee_detail(
    portee: Portee,
    mb: MiseBas,
    femelle_code: str,
    male_code: str,
    pesees: list[Pesee],
    lapereaux: list[Lapin],
    vendus: int,
    rules: ElevageRules,
) -> PorteeDetailOut:
    vivants_naissance = max(0, mb.nes - mb.morts)
    disponibles = effectif_disponible_vente(
        vivants_naissance=vivants_naissance,
        morts_maternite=portee.morts_maternite,
        morts_engraissement=portee.morts_engraissement,
        deja_vendus=vendus,
    )
    tx_mat = round(taux_mortalite(portee.morts_maternite, vivants_naissance), 4)
    base_sevre = portee.effectif_sevre or 0
    tx_eng = round(taux_mortalite(portee.morts_engraissement, base_sevre), 4)
    alerte = (
        tx_mat > rules.mortalite_maternite_max
        or tx_eng > rules.mortalite_engraissement_max
    )
    return PorteeDetailOut(
        id=portee.id,
        mise_bas_id=portee.mise_bas_id,
        femelle_code=femelle_code,
        male_code=male_code,
        date_mise_bas=mb.date,
        date_sevrage_prevue=portee.date_sevrage,
        date_vente_prevue=portee.date_vente_prevue,
        sevrage_effectif_date=portee.sevrage_effectif_date,
        nes=mb.nes,
        males_naissance=mb.males,
        femelles_naissance=mb.femelles,
        morts_naissance=mb.morts,
        morts_maternite=portee.morts_maternite,
        morts_engraissement=portee.morts_engraissement,
        effectif_sevre=portee.effectif_sevre,
        vendus=vendus,
        disponibles=disponibles,
        taux_mortalite_maternite=tx_mat,
        taux_mortalite_engraissement=tx_eng,
        alerte_mortalite=alerte,
        pesees=[PeseeOut.model_validate(p) for p in pesees],
        lapereaux=[LapereauPorteeOut.model_validate(lap) for lap in lapereaux],
    )


def list_portees(db: Session, elevage_id: uuid.UUID) -> list[PorteeDetailOut]:
    rules = parametre_service.get_rules_for_elevage(db, elevage_id)
    portees = engraissement_repo.list_portees(db, elevage_id)
    mises_bas = {m.id: m for m in reproduction_repo.list_mises_bas_in_elevage(db, elevage_id)}
    saillies = {s.id: s for s in reproduction_repo.list_saillies(db, elevage_id)}
    codes = {lapin.id: lapin.code for lapin in lapin_repo.list_lapins(db, elevage_id)}

    pesees_by_portee: dict[uuid.UUID, list[Pesee]] = defaultdict(list)
    for pesee in engraissement_repo.list_pesees(db, elevage_id):
        pesees_by_portee[pesee.portee_id].append(pesee)

    lapereaux_by_portee: dict[uuid.UUID, list[Lapin]] = defaultdict(list)
    for lap in lapin_repo.list_lapins_with_portee(db, elevage_id):
        if lap.portee_id is not None:
            lapereaux_by_portee[lap.portee_id].append(lap)

    vendus_by_portee: dict[uuid.UUID, int] = defaultdict(int)
    for vente in engraissement_repo.list_ventes(db, elevage_id):
        vendus_by_portee[vente.portee_id] += vente.quantite

    result: list[PorteeDetailOut] = []
    for portee in portees:
        mb = mises_bas[portee.mise_bas_id]
        saillie = saillies[mb.saillie_id]
        femelle_code = codes.get(saillie.femelle_id, "?")
        male_code = codes.get(saillie.male_id, "?")
        result.append(
            _format_portee_detail(
                portee,
                mb,
                femelle_code,
                male_code,
                pesees_by_portee[portee.id],
                lapereaux_by_portee[portee.id],
                vendus_by_portee[portee.id],
                rules,
            )
        )
    return result


def get_portee_detail(
    db: Session, portee_id: uuid.UUID, elevage_id: uuid.UUID
) -> PorteeDetailOut:
    rules = parametre_service.get_rules_for_elevage(db, elevage_id)
    portee, mb, saillie = _load_portee_context(db, portee_id, elevage_id)
    femelle = lapin_repo.get_lapin_by_id(db, saillie.femelle_id, elevage_id)
    male = lapin_repo.get_lapin_by_id(db, saillie.male_id, elevage_id)
    femelle_code = femelle.code if femelle else "?"
    male_code = male.code if male else "?"
    pesees = [
        p for p in engraissement_repo.list_pesees(db, elevage_id) if p.portee_id == portee.id
    ]
    lapereaux = lapin_repo.list_lapins_for_portee(db, portee.id, elevage_id)
    vendus = sum(
        v.quantite for v in engraissement_repo.list_ventes_for_portee(db, portee.id, elevage_id)
    )
    return _format_portee_detail(
        portee, mb, femelle_code, male_code, pesees, lapereaux, vendus, rules
    )


def record_sevrage(
    db: Session, portee_id: uuid.UUID, elevage_id: uuid.UUID, payload: SevrageIn
) -> PorteeDetailOut:
    portee, mb, saillie = _load_portee_context(db, portee_id, elevage_id)
    if portee.sevrage_effectif_date is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Cette portée est déjà sevrée")

    vivants = max(0, mb.nes - mb.morts)
    try:
        sevre = valider_sevrage(
            date_mise_bas=mb.date,
            date_sevrage_effective=payload.date,
            vivants_naissance=vivants,
            morts_maternite=payload.morts_maternite,
        )
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from None

    portee.sevrage_effectif_date = payload.date
    portee.morts_maternite = payload.morts_maternite
    portee.effectif_sevre = sevre

    femelle = lapin_repo.get_lapin_by_id(db, saillie.femelle_id, elevage_id)
    if femelle is not None and femelle.statut == StatutLapin.ALLAITANTE.value:
        femelle.statut = StatutLapin.VIDE.value

    db.commit()
    return get_portee_detail(db, portee.id, elevage_id)


def update_mortalite_engraissement(
    db: Session,
    portee_id: uuid.UUID,
    elevage_id: uuid.UUID,
    payload: MortaliteEngraissementIn,
) -> PorteeDetailOut:
    portee, _, _ = _load_portee_context(db, portee_id, elevage_id)
    if portee.sevrage_effectif_date is None or portee.effectif_sevre is None:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "La portée doit d'abord être sevrée"
        )
    vendus = sum(
        v.quantite for v in engraissement_repo.list_ventes_for_portee(db, portee.id, elevage_id)
    )
    max_pertes = max(0, portee.effectif_sevre - vendus)
    if payload.morts_engraissement > max_pertes:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"Les pertes ne peuvent pas dépasser {max_pertes} lapin(s) non vendu(s)",
        )
    portee.morts_engraissement = payload.morts_engraissement
    db.commit()
    return get_portee_detail(db, portee.id, elevage_id)


def add_pesee(
    db: Session, portee_id: uuid.UUID, elevage_id: uuid.UUID, payload: PeseeCreateIn
) -> PeseeOut:
    portee, mb, _ = _load_portee_context(db, portee_id, elevage_id)
    if payload.date < mb.date:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "La date de pesée ne peut pas précéder la mise bas",
        )
    pesee = Pesee(
        elevage_id=elevage_id,
        portee_id=portee.id,
        date=payload.date,
        poids_moyen_g=payload.poids_moyen_g,
    )
    engraissement_repo.create_pesee(db, pesee)
    db.commit()
    db.refresh(pesee)
    return PeseeOut.model_validate(pesee)


def update_portee(
    db: Session, portee_id: uuid.UUID, elevage_id: uuid.UUID, payload: PorteeUpdateIn
) -> PorteeDetailOut:
    portee, mb, _ = _load_portee_context(db, portee_id, elevage_id)
    fields = payload.model_fields_set
    vivants = max(0, mb.nes - mb.morts)
    vendus = sum(
        v.quantite for v in engraissement_repo.list_ventes_for_portee(db, portee.id, elevage_id)
    )

    new_morts_mat = (
        payload.morts_maternite
        if "morts_maternite" in fields and payload.morts_maternite is not None
        else portee.morts_maternite
    )
    new_morts_eng = (
        payload.morts_engraissement
        if "morts_engraissement" in fields and payload.morts_engraissement is not None
        else portee.morts_engraissement
    )
    new_sevrage_date = (
        payload.sevrage_effectif_date
        if "sevrage_effectif_date" in fields
        else portee.sevrage_effectif_date
    )

    if new_sevrage_date is not None:
        try:
            new_sevre = valider_sevrage(
                date_mise_bas=mb.date,
                date_sevrage_effective=new_sevrage_date,
                vivants_naissance=vivants,
                morts_maternite=new_morts_mat,
            )
        except ValueError as exc:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from None
        portee.sevrage_effectif_date = new_sevrage_date
        portee.effectif_sevre = new_sevre
    else:
        if new_morts_mat > vivants:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                "Les pertes maternité dépassent les lapereaux vivants",
            )

    if new_morts_mat + new_morts_eng + vendus > vivants:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Les pertes et ventes dépassent l'effectif vivant à la naissance",
        )

    portee.morts_maternite = new_morts_mat
    portee.morts_engraissement = new_morts_eng
    db.commit()
    return get_portee_detail(db, portee.id, elevage_id)


def delete_pesee(db: Session, pesee_id: uuid.UUID, elevage_id: uuid.UUID) -> None:
    pesee = engraissement_repo.get_pesee_by_id(db, pesee_id, elevage_id)
    if pesee is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pesée introuvable")
    engraissement_repo.delete_pesee(db, pesee)
    db.commit()


def delete_portee(db: Session, portee_id: uuid.UUID, elevage_id: uuid.UUID) -> None:
    portee, _, _ = _load_portee_context(db, portee_id, elevage_id)
    vendus = engraissement_repo.list_ventes_for_portee(db, portee.id, elevage_id)
    if vendus:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Impossible de supprimer une portée ayant des ventes associées",
        )
    engraissement_repo.delete_portee(db, portee)
    db.commit()


def _next_unique_code(
    existing_codes: set[str], prefix: str, suffix_letter: str, start_idx: int
) -> tuple[str, int]:
    idx = start_idx
    while True:
        candidate = f"{prefix}-{suffix_letter}{idx}"[:50]
        if candidate.lower() not in existing_codes:
            existing_codes.add(candidate.lower())
            return candidate, idx + 1
        idx += 1


def creer_lapereaux_pour_portee(
    db: Session,
    *,
    elevage_id: uuid.UUID,
    portee_id: uuid.UUID,
    mere: Lapin | None,
    pere: Lapin | None,
    mere_id: uuid.UUID,
    pere_id: uuid.UUID,
    date_naissance: date,
    nb_males: int,
    nb_femelles: int,
    nb_inconnus: int = 0,
    prefixe_code: str | None = None,
    race: str | None = None,
    couleur: str | None = None,
) -> list[Lapin]:
    """Crée des fiches Lapin individuelles liées à une portée et à ses parents."""
    mere_code = mere.code if mere else "P"
    prefix_raw = prefixe_code.strip() if prefixe_code else ""
    prefix = prefix_raw or f"{mere_code}-{date_naissance.strftime('%y%m%d')}"

    if race and race.strip():
        resolved_race: str | None = race.strip()
    elif mere and mere.race and pere and pere.race:
        resolved_race = (
            mere.race if mere.race.lower() == pere.race.lower() else f"{mere.race} × {pere.race}"
        )[:100]
    else:
        resolved_race = (mere.race if mere else None) or (pere.race if pere else None)

    resolved_couleur = couleur.strip() if couleur and couleur.strip() else None
    existing_codes = {lap.code.lower() for lap in lapin_repo.list_lapins(db, elevage_id)}

    created: list[Lapin] = []
    batches = [
        (nb_males, SexeLapin.MALE.value, "M"),
        (nb_femelles, SexeLapin.FEMELLE.value, "F"),
        (nb_inconnus, SexeLapin.INCONNU.value, "L"),
    ]
    for count, sexe_val, letter in batches:
        idx = 1
        for _ in range(count):
            code, idx = _next_unique_code(existing_codes, prefix, letter, idx)
            lap = Lapin(
                elevage_id=elevage_id,
                code=code,
                sexe=sexe_val,
                race=resolved_race,
                couleur=resolved_couleur,
                date_naissance=date_naissance,
                mere_id=mere_id,
                pere_id=pere_id,
                portee_id=portee_id,
                statut=StatutLapin.ENGRAISSEMENT.value,
            )
            lapin_repo.create_lapin(db, lap)
            created.append(lap)
    return created


def generer_lapereaux_depuis_portee(
    db: Session,
    portee_id: uuid.UUID,
    elevage_id: uuid.UUID,
    payload: GenererLapereauxIn,
) -> PorteeDetailOut:
    total_demande = payload.nb_males + payload.nb_femelles
    if total_demande <= 0:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Indiquez au moins 1 mâle ou 1 femelle à créer",
        )

    portee, mb, saillie = _load_portee_context(db, portee_id, elevage_id)
    vivants_actuels = max(
        0, (mb.nes - mb.morts) - portee.morts_maternite - portee.morts_engraissement
    )
    deja_generes = len(lapin_repo.list_lapins_for_portee(db, portee.id, elevage_id))
    restants = max(0, vivants_actuels - deja_generes)
    if total_demande > restants:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"Impossible de créer {total_demande} fiche(s) : "
            f"il reste {restants} lapereau(x) non généré(s) sur cette portée",
        )

    mere = lapin_repo.get_lapin_by_id(db, saillie.femelle_id, elevage_id)
    pere = lapin_repo.get_lapin_by_id(db, saillie.male_id, elevage_id)
    creer_lapereaux_pour_portee(
        db,
        elevage_id=elevage_id,
        portee_id=portee.id,
        mere=mere,
        pere=pere,
        mere_id=saillie.femelle_id,
        pere_id=saillie.male_id,
        date_naissance=mb.date,
        nb_males=payload.nb_males,
        nb_femelles=payload.nb_femelles,
        prefixe_code=payload.prefixe_code,
        race=payload.race,
        couleur=payload.couleur or (mere.couleur if mere else None),
    )
    db.commit()
    return get_portee_detail(db, portee.id, elevage_id)


def get_rationnement(
    db: Session, elevage_id: uuid.UUID, date_calcul: date
) -> RationnementOut:
    rules = parametre_service.get_rules_for_elevage(db, elevage_id)
    lapins = [lapin for lapin in lapin_repo.list_lapins(db, elevage_id) if lapin.actif]

    lignes: list[RationLigneOut] = []
    categories = [
        ("Femelles vides / reproducteurs", {StatutLapin.VIDE, StatutLapin.REPRODUCTEUR}),
        ("Femelles gestantes", {StatutLapin.GESTANTE}),
        ("Femelles allaitantes", {StatutLapin.ALLAITANTE}),
    ]
    for label, statuts in categories:
        count = sum(1 for lapin in lapins if StatutLapin(lapin.statut) in statuts)
        if count > 0:
            unit_g = ration_statut_adulte_g(next(iter(statuts)), rules)
            lignes.append(
                RationLigneOut(
                    categorie=label,
                    effectif=count,
                    ration_unitaire_g=unit_g,
                    total_g=count * unit_g,
                )
            )

    portees = list_portees(db, elevage_id)
    engraissement_total = 0
    engraissement_lapereaux = 0
    for portee in portees:
        if portee.sevrage_effectif_date is not None and portee.disponibles > 0:
            age_jours = max(rules.sevrage_jours, (date_calcul - portee.date_mise_bas).days)
            engraissement_total += ration_engraissement_g(
                age_jours, rules, effectif=portee.disponibles
            )
            engraissement_lapereaux += portee.disponibles

    if engraissement_lapereaux > 0:
        moy_g = round(engraissement_total / engraissement_lapereaux)
        lignes.append(
            RationLigneOut(
                categorie="Lapereaux en engraissement (base 400–480 g / 4 lap.)",
                effectif=engraissement_lapereaux,
                ration_unitaire_g=moy_g,
                total_g=engraissement_total,
            )
        )

    total_g = sum(ligne.total_g for ligne in lignes)
    return RationnementOut(
        date_calcul=date_calcul,
        lignes=lignes,
        total_g_par_jour=total_g,
        total_kg_par_jour=round(total_g / 1000, 3),
    )
