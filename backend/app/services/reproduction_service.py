import uuid
from collections import defaultdict
from datetime import date

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.domain.consanguinite import LapinPedigree, analyser_renouvellement
from app.domain.lapin import SexeLapin, StatutLapin
from app.domain.reproduction import (
    date_mise_bas_estimee,
    date_palpation_estimee,
    date_prochaine_saillie,
    date_sevrage,
    date_vente,
    ratio_ok,
    taux_fecondite,
    taux_fertilite,
    valider_mise_bas,
    valider_saillie,
)
from app.domain.rules import ElevageRules
from app.models import MiseBas, Palpation, Portee, Saillie
from app.repositories import lapin_repo, reproduction_repo
from app.schemas.reproduction import (
    CompatibiliteCoupleOut,
    ConsanguiniteAnalyseOut,
    MiseBasCreateIn,
    MiseBasOut,
    PalpationCreateIn,
    PalpationOut,
    PorteeOut,
    RatioOut,
    RecommandationRenouvellementOut,
    ReleveCroisableOut,
    ReproductionResumeOut,
    SaillieCreateIn,
    SaillieOut,
    SaillieUpdateIn,
)
from app.services import engraissement_service, parametre_service


def _format_portee(portee: Portee, date_mb, rules: ElevageRules) -> PorteeOut:
    return PorteeOut(
        id=portee.id,
        mise_bas_id=portee.mise_bas_id,
        date_sevrage=portee.date_sevrage,
        date_vente_prevue=portee.date_vente_prevue,
        date_prochaine_saillie=date_prochaine_saillie(date_mb, rules),
    )


def _format_mise_bas(
    mb: MiseBas, portee: Portee | None, rules: ElevageRules
) -> MiseBasOut:
    return MiseBasOut(
        id=mb.id,
        saillie_id=mb.saillie_id,
        date=mb.date,
        nes=mb.nes,
        morts=mb.morts,
        males=mb.males,
        femelles=mb.femelles,
        vivants=max(0, mb.nes - mb.morts),
        portee=_format_portee(portee, mb.date, rules) if portee else None,
    )


def _format_saillie(
    saillie: Saillie,
    codes_by_id: dict[uuid.UUID, str],
    palpation: Palpation | None,
    mise_bas: MiseBas | None,
    portee: Portee | None,
    rules: ElevageRules,
) -> SaillieOut:
    return SaillieOut(
        id=saillie.id,
        elevage_id=saillie.elevage_id,
        femelle_id=saillie.femelle_id,
        male_id=saillie.male_id,
        femelle_code=codes_by_id.get(saillie.femelle_id, "?"),
        male_code=codes_by_id.get(saillie.male_id, "?"),
        date_saillie=saillie.date_saillie,
        date_palpation_estimee=date_palpation_estimee(saillie.date_saillie),
        mise_bas_estimee=saillie.mise_bas_estimee,
        created_at=saillie.created_at,
        palpation=PalpationOut.model_validate(palpation) if palpation else None,
        mise_bas=_format_mise_bas(mise_bas, portee, rules) if mise_bas else None,
    )


def list_saillies(db: Session, elevage_id: uuid.UUID) -> list[SaillieOut]:
    rules = parametre_service.get_rules_for_elevage(db, elevage_id)
    saillies = reproduction_repo.list_saillies(db, elevage_id)
    lapins = lapin_repo.list_lapins(db, elevage_id)
    codes_by_id = {lapin.id: lapin.code for lapin in lapins}
    palpations = {
        p.saillie_id: p for p in reproduction_repo.list_palpations_in_elevage(db, elevage_id)
    }
    mises_bas = {
        m.saillie_id: m for m in reproduction_repo.list_mises_bas_in_elevage(db, elevage_id)
    }
    portees = {
        pt.mise_bas_id: pt for pt in reproduction_repo.list_portees_in_elevage(db, elevage_id)
    }

    result: list[SaillieOut] = []
    for s in saillies:
        mb = mises_bas.get(s.id)
        pt = portees.get(mb.id) if mb else None
        result.append(_format_saillie(s, codes_by_id, palpations.get(s.id), mb, pt, rules))
    return result


def create_saillie(
    db: Session, elevage_id: uuid.UUID, payload: SaillieCreateIn
) -> SaillieOut:
    femelle = lapin_repo.get_lapin_by_id(db, payload.femelle_id, elevage_id)
    if femelle is None:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Femelle introuvable dans cet élevage"
        )
    male = lapin_repo.get_lapin_by_id(db, payload.male_id, elevage_id)
    if male is None:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Mâle introuvable dans cet élevage"
        )

    try:
        valider_saillie(
            femelle_id=femelle.id,
            femelle_sexe=SexeLapin(femelle.sexe),
            femelle_statut=StatutLapin(femelle.statut),
            femelle_actif=femelle.actif,
            male_id=male.id,
            male_sexe=SexeLapin(male.sexe),
            male_statut=StatutLapin(male.statut),
            male_actif=male.actif,
        )
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from None

    rules = parametre_service.get_rules_for_elevage(db, elevage_id)
    saillie = Saillie(
        elevage_id=elevage_id,
        femelle_id=femelle.id,
        male_id=male.id,
        date_saillie=payload.date_saillie,
        mise_bas_estimee=date_mise_bas_estimee(payload.date_saillie, rules),
    )
    reproduction_repo.create_saillie(db, saillie)
    db.commit()
    db.refresh(saillie)
    return _format_saillie(
        saillie, {femelle.id: femelle.code, male.id: male.code}, None, None, None, rules
    )


def update_saillie(
    db: Session, saillie_id: uuid.UUID, elevage_id: uuid.UUID, payload: SaillieUpdateIn
) -> SaillieOut:
    saillie = reproduction_repo.get_saillie_by_id(db, saillie_id, elevage_id)
    if saillie is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Saillie introuvable")

    fields = payload.model_fields_set
    new_femelle_id = (
        payload.femelle_id if "femelle_id" in fields and payload.femelle_id else saillie.femelle_id
    )
    new_male_id = (
        payload.male_id if "male_id" in fields and payload.male_id else saillie.male_id
    )
    new_date = (
        payload.date_saillie
        if "date_saillie" in fields and payload.date_saillie
        else saillie.date_saillie
    )

    femelle = lapin_repo.get_lapin_by_id(db, new_femelle_id, elevage_id)
    male = lapin_repo.get_lapin_by_id(db, new_male_id, elevage_id)
    if femelle is None or male is None:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Reproducteur introuvable dans cet élevage"
        )
    if femelle.id == male.id:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Un lapin ne peut pas s'accoupler avec lui-même"
        )
    if femelle.sexe != SexeLapin.FEMELLE.value or male.sexe != SexeLapin.MALE.value:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Les sexes des reproducteurs sont incompatibles"
        )

    palpation = reproduction_repo.get_palpation_by_saillie(db, saillie.id, elevage_id)
    mise_bas = reproduction_repo.get_mise_bas_by_saillie(db, saillie.id, elevage_id)
    if palpation and new_date > palpation.date:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "La date de saillie ne peut pas dépasser la date de palpation",
        )
    if mise_bas and new_date > mise_bas.date:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "La date de saillie ne peut pas dépasser la date de mise bas",
        )

    rules = parametre_service.get_rules_for_elevage(db, elevage_id)
    saillie.femelle_id = femelle.id
    saillie.male_id = male.id
    saillie.date_saillie = new_date
    saillie.mise_bas_estimee = date_mise_bas_estimee(new_date, rules)
    db.commit()
    db.refresh(saillie)

    portees = {
        pt.mise_bas_id: pt for pt in reproduction_repo.list_portees_in_elevage(db, elevage_id)
    }
    portee = portees.get(mise_bas.id) if mise_bas else None
    return _format_saillie(
        saillie,
        {femelle.id: femelle.code, male.id: male.code},
        palpation,
        mise_bas,
        portee,
        rules,
    )


def delete_saillie(db: Session, saillie_id: uuid.UUID, elevage_id: uuid.UUID) -> None:
    saillie = reproduction_repo.get_saillie_by_id(db, saillie_id, elevage_id)
    if saillie is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Saillie introuvable")
    reproduction_repo.delete_saillie(db, saillie)
    db.commit()


def record_palpation(
    db: Session, saillie_id: uuid.UUID, elevage_id: uuid.UUID, payload: PalpationCreateIn
) -> PalpationOut:
    saillie = reproduction_repo.get_saillie_by_id(db, saillie_id, elevage_id)
    if saillie is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Saillie introuvable")
    if reproduction_repo.get_palpation_by_saillie(db, saillie_id, elevage_id) is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Palpation déjà enregistrée pour cette saillie"
        )
    if reproduction_repo.get_mise_bas_by_saillie(db, saillie_id, elevage_id) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Une mise bas est déjà enregistrée")
    if payload.date < saillie.date_saillie:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "La date de palpation ne peut pas précéder la saillie",
        )

    femelle = lapin_repo.get_lapin_by_id(db, saillie.femelle_id, elevage_id)
    if femelle is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Femelle introuvable")

    palpation = Palpation(
        elevage_id=elevage_id,
        saillie_id=saillie.id,
        date=payload.date,
        positive=payload.positive,
    )
    reproduction_repo.create_palpation(db, palpation)
    femelle.statut = StatutLapin.GESTANTE.value if payload.positive else StatutLapin.VIDE.value
    db.commit()
    db.refresh(palpation)
    return PalpationOut.model_validate(palpation)


def record_mise_bas(
    db: Session, saillie_id: uuid.UUID, elevage_id: uuid.UUID, payload: MiseBasCreateIn
) -> MiseBasOut:
    saillie = reproduction_repo.get_saillie_by_id(db, saillie_id, elevage_id)
    if saillie is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Saillie introuvable")
    if reproduction_repo.get_mise_bas_by_saillie(db, saillie_id, elevage_id) is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Mise bas déjà enregistrée pour cette saillie"
        )

    palpation = reproduction_repo.get_palpation_by_saillie(db, saillie_id, elevage_id)
    if palpation is not None and not palpation.positive:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Impossible d'enregistrer une mise bas après une palpation négative",
        )

    try:
        valider_mise_bas(
            date_saillie=saillie.date_saillie,
            date_mise_bas=payload.date,
            nes=payload.nes,
            morts=payload.morts,
            males=payload.males,
            femelles=payload.femelles,
        )
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from None

    femelle = lapin_repo.get_lapin_by_id(db, saillie.femelle_id, elevage_id)
    if femelle is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Femelle introuvable")

    rules = parametre_service.get_rules_for_elevage(db, elevage_id)
    mise_bas = MiseBas(
        elevage_id=elevage_id,
        saillie_id=saillie.id,
        date=payload.date,
        nes=payload.nes,
        morts=payload.morts,
        males=payload.males,
        femelles=payload.femelles,
    )
    portee = Portee(
        elevage_id=elevage_id,
        mise_bas_id=uuid.uuid4(),
        date_sevrage=date_sevrage(payload.date, rules),
        date_vente_prevue=date_vente(payload.date, rules),
    )
    reproduction_repo.create_mise_bas_et_portee(db, mise_bas, portee)
    femelle.statut = StatutLapin.ALLAITANTE.value

    vivants = max(0, payload.nes - payload.morts)
    if vivants > 0:
        pere = lapin_repo.get_lapin_by_id(db, saillie.male_id, elevage_id)
        nb_males = min(payload.males, vivants)
        nb_femelles = min(payload.femelles, max(0, vivants - nb_males))
        nb_inconnus = max(0, vivants - nb_males - nb_femelles)
        engraissement_service.creer_lapereaux_pour_portee(
            db,
            elevage_id=elevage_id,
            portee_id=portee.id,
            mere=femelle,
            pere=pere,
            mere_id=saillie.femelle_id,
            pere_id=saillie.male_id,
            date_naissance=payload.date,
            nb_males=nb_males,
            nb_femelles=nb_femelles,
            nb_inconnus=nb_inconnus,
        )

    db.commit()
    db.refresh(mise_bas)
    db.refresh(portee)
    return _format_mise_bas(mise_bas, portee, rules)


def get_ratio(db: Session, elevage_id: uuid.UUID) -> RatioOut:
    rules = parametre_service.get_rules_for_elevage(db, elevage_id)
    reproducteurs = reproduction_repo.list_reproducteurs_actifs(db, elevage_id)
    nb_males = sum(1 for r in reproducteurs if r.sexe == SexeLapin.MALE.value)
    nb_femelles = sum(1 for r in reproducteurs if r.sexe == SexeLapin.FEMELLE.value)
    cible = rules.ratio_femelles_par_male
    ok = ratio_ok(nb_males, nb_femelles, rules)
    ratio_actuel = round(nb_femelles / nb_males, 2) if nb_males > 0 else None

    alerte = None
    if not ok:
        if nb_males == 0:
            alerte = f"Aucun mâle reproducteur actif pour {nb_femelles} femelle(s)"
        else:
            alerte = (
                f"Ratio dépassé ({nb_femelles} femelles pour {nb_males} mâle(s), "
                f"cible ≤ {cible}:1)"
            )

    return RatioOut(
        nb_males=nb_males,
        nb_femelles=nb_femelles,
        ratio_femelles_par_male_cible=cible,
        ratio_actuel=ratio_actuel,
        ratio_ok=ok,
        alerte=alerte,
    )


def get_resume(db: Session, elevage_id: uuid.UUID) -> ReproductionResumeOut:
    rules = parametre_service.get_rules_for_elevage(db, elevage_id)
    saillies = reproduction_repo.list_saillies(db, elevage_id)
    palpations = reproduction_repo.list_palpations_in_elevage(db, elevage_id)
    mises_bas = reproduction_repo.list_mises_bas_in_elevage(db, elevage_id)

    total_saillies = len(saillies)
    palpations_positives = sum(1 for p in palpations if p.positive)
    total_mises_bas = len(mises_bas)

    return ReproductionResumeOut(
        total_saillies=total_saillies,
        palpations_positives=palpations_positives,
        total_mises_bas=total_mises_bas,
        taux_fertilite=round(taux_fertilite(palpations_positives, total_saillies), 4),
        taux_fertilite_cible=rules.taux_fertilite_cible,
        taux_fecondite=round(taux_fecondite(total_mises_bas, palpations_positives), 4),
        taux_fecondite_cible=rules.taux_fecondite_cible,
        ratio=get_ratio(db, elevage_id),
    )


def get_analyse_consanguinite(
    db: Session, elevage_id: uuid.UUID, today: date
) -> ConsanguiniteAnalyseOut:
    rules = parametre_service.get_rules_for_elevage(db, elevage_id)
    lapins = lapin_repo.list_lapins(db, elevage_id)
    saillies = {s.id: s for s in reproduction_repo.list_saillies(db, elevage_id)}
    mises_bas = reproduction_repo.list_mises_bas_in_elevage(db, elevage_id)

    nb_portees_par_lapin: dict[str, int] = defaultdict(int)
    for mb in mises_bas:
        saillie = saillies.get(mb.saillie_id)
        if saillie:
            nb_portees_par_lapin[str(saillie.femelle_id)] += 1
            nb_portees_par_lapin[str(saillie.male_id)] += 1

    pedigrees = [
        LapinPedigree(
            id=str(lap.id),
            code=lap.code,
            nom=lap.nom,
            sexe=SexeLapin(lap.sexe),
            race=lap.race,
            couleur=lap.couleur,
            date_naissance=lap.date_naissance,
            mere_id=str(lap.mere_id) if lap.mere_id else None,
            pere_id=str(lap.pere_id) if lap.pere_id else None,
            statut=StatutLapin(lap.statut),
            actif=lap.actif,
        )
        for lap in lapins
    ]
    analyse = analyser_renouvellement(pedigrees, nb_portees_par_lapin, today, rules)

    return ConsanguiniteAnalyseOut(
        couples_actuels=[
            CompatibiliteCoupleOut(
                femelle_id=c.femelle_id,
                femelle_code=c.femelle_code,
                male_id=c.male_id,
                male_code=c.male_code,
                compatible=c.compatible,
                taux_consanguinite=c.taux_consanguinite,
                niveau=c.niveau,
                motif=c.motif,
                ancetres_communs=list(c.ancetres_communs),
            )
            for c in analyse.couples_actuels
        ],
        recommandations=[
            RecommandationRenouvellementOut(
                reproducteur_id=r.reproducteur_id,
                code=r.code,
                sexe=r.sexe,
                race=r.race,
                couleur=r.couleur,
                age_mois=r.age_mois,
                nb_portees=r.nb_portees,
                nb_partenaires_compatibles=r.nb_partenaires_compatibles,
                priorite=r.priorite,
                raison=r.raison,
                descendants_croisables=list(r.descendants_croisables),
                conseil_externe=r.conseil_externe,
            )
            for r in analyse.recommandations
        ],
        releve_croisable=[
            ReleveCroisableOut(
                id=rel.id,
                code=rel.code,
                nom=rel.nom,
                sexe=rel.sexe,
                race=rel.race,
                couleur=rel.couleur,
                statut=rel.statut,
                date_naissance=rel.date_naissance,
                age_jours=rel.age_jours,
                date_maturite_repro=rel.date_maturite_repro,
                pret_reproduction=rel.pret_reproduction,
                partenaires_compatibles=list(rel.partenaires_compatibles),
            )
            for rel in analyse.releve_croisable
        ],
    )
