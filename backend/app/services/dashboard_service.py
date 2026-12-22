import uuid
from collections import defaultdict
from datetime import date

from sqlalchemy.orm import Session

from app.domain.dashboard import (
    AlerteMetier,
    calculer_cout_par_lapin_vendu,
    evaluer_kpis,
    generer_alertes_portee,
    generer_alertes_saillie,
)
from app.domain.engraissement import effectif_disponible_vente
from app.domain.lapin import SexeLapin
from app.domain.reproduction import ratio_ok
from app.models import ModuleApp, NiveauAcces, Utilisateur
from app.repositories import (
    depense_repo,
    engraissement_repo,
    lapin_repo,
    reproduction_repo,
    utilisateur_repo,
)
from app.schemas.dashboard import AlerteOut, DashboardOut, KpiOut, RentabiliteOut
from app.services import auth_service, parametre_service


def _can_see_finance(db: Session, user: Utilisateur) -> bool:
    rows = utilisateur_repo.list_permissions_for_user(db, user.id, user.elevage_id)
    perms = auth_service.build_effective_permissions(user.role, rows)
    return (
        perms[ModuleApp.DEPENSES] != NiveauAcces.AUCUN
        and perms[ModuleApp.VENTES] != NiveauAcces.AUCUN
    )


def get_dashboard(
    db: Session, user: Utilisateur, *, today: date
) -> DashboardOut:
    elevage_id = user.elevage_id
    rules = parametre_service.get_rules_for_elevage(db, elevage_id)

    lapins = lapin_repo.list_lapins(db, elevage_id)
    codes = {lapin.id: lapin.code for lapin in lapins}
    actifs = [lapin for lapin in lapins if lapin.actif]

    reproducteurs = reproduction_repo.list_reproducteurs_actifs(db, elevage_id)
    nb_males = sum(1 for r in reproducteurs if r.sexe == SexeLapin.MALE.value)
    nb_femelles = sum(1 for r in reproducteurs if r.sexe == SexeLapin.FEMELLE.value)

    saillies = reproduction_repo.list_saillies(db, elevage_id)
    palpations = {
        p.saillie_id: p for p in reproduction_repo.list_palpations_in_elevage(db, elevage_id)
    }
    mises_bas = reproduction_repo.list_mises_bas_in_elevage(db, elevage_id)
    mises_bas_by_saillie = {mb.saillie_id: mb for mb in mises_bas}
    mises_bas_by_id = {mb.id: mb for mb in mises_bas}
    saillies_by_id = {s.id: s for s in saillies}
    portees = engraissement_repo.list_portees(db, elevage_id)
    ventes = engraissement_repo.list_ventes(db, elevage_id)

    vendus_by_portee: dict[uuid.UUID, int] = defaultdict(int)
    for v in ventes:
        vendus_by_portee[v.portee_id] += v.quantite

    saillies_par_femelle: dict[uuid.UUID, list[date]] = defaultdict(list)
    for s in saillies:
        saillies_par_femelle[s.femelle_id].append(s.date_saillie)

    kpis_dict = evaluer_kpis(
        total_saillies=len(saillies),
        palpations_positives=sum(1 for p in palpations.values() if p.positive),
        total_mises_bas=len(mises_bas),
        total_nes=sum(mb.nes for mb in mises_bas),
        total_vivants_naissance=sum(max(0, mb.nes - mb.morts) for mb in mises_bas),
        total_morts_maternite=sum(pt.morts_maternite for pt in portees),
        total_sevres=sum(pt.effectif_sevre or 0 for pt in portees),
        total_morts_engraissement=sum(pt.morts_engraissement for pt in portees),
        saillies_par_femelle=saillies_par_femelle,
        rules=rules,
    )

    alertes_metier: list[AlerteMetier] = []
    for s in saillies:
        palp = palpations.get(s.id)
        mb = mises_bas_by_saillie.get(s.id)
        alertes_metier.extend(
            generer_alertes_saillie(
                saillie_id=str(s.id),
                femelle_code=codes.get(s.femelle_id, "?"),
                date_saillie=s.date_saillie,
                mise_bas_estimee=s.mise_bas_estimee,
                a_palpation=palp is not None,
                palpation_positive=palp.positive if palp else None,
                a_mise_bas=mb is not None,
                today=today,
            )
        )

    for pt in portees:
        mb = mises_bas_by_id.get(pt.mise_bas_id)
        saillie = saillies_by_id.get(mb.saillie_id) if mb else None
        femelle_code = codes.get(saillie.femelle_id, "?") if saillie else "?"
        vivants = max(0, mb.nes - mb.morts) if mb else 0
        disponibles = effectif_disponible_vente(
            vivants_naissance=vivants,
            morts_maternite=pt.morts_maternite,
            morts_engraissement=pt.morts_engraissement,
            deja_vendus=vendus_by_portee[pt.id],
        )
        alertes_metier.extend(
            generer_alertes_portee(
                portee_id=str(pt.id),
                femelle_code=femelle_code,
                date_sevrage_prevue=pt.date_sevrage,
                sevrage_effectif=pt.sevrage_effectif_date is not None,
                date_vente_prevue=pt.date_vente_prevue,
                disponibles=disponibles,
                today=today,
            )
        )

    alertes_metier.sort(key=lambda a: (a.echeance, a.type_alerte))

    rentabilite: RentabiliteOut | None = None
    if _can_see_finance(db, user):
        depenses = depense_repo.list_depenses(db, elevage_id)
        total_depenses = round(sum(float(d.montant) for d in depenses), 2)
        total_ventes = round(sum(float(v.prix) for v in ventes), 2)
        lapins_vendus = sum(v.quantite for v in ventes)
        rentabilite = RentabiliteOut(
            total_depenses=total_depenses,
            total_ventes=total_ventes,
            lapins_vendus=lapins_vendus,
            cout_par_lapin_vendu=calculer_cout_par_lapin_vendu(total_depenses, lapins_vendus),
            marge_nette=round(total_ventes - total_depenses, 2),
        )

    return DashboardOut(
        date_reference=today,
        nb_lapins_actifs=len(actifs),
        nb_femelles_reproductrices=nb_femelles,
        nb_males_reproducteurs=nb_males,
        ratio_ok=ratio_ok(nb_males, nb_femelles, rules),
        kpis=KpiOut(**kpis_dict),
        rentabilite=rentabilite,
        alertes=[
            AlerteOut(
                type_alerte=a.type_alerte,
                titre=a.titre,
                echeance=a.echeance,
                jours_restants=a.jours_restants,
                en_retard=a.en_retard,
                cible_id=a.cible_id,
                femelle_code=a.femelle_code,
            )
            for a in alertes_metier
        ],
    )
