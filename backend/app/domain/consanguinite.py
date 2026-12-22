"""Analyse généalogique pure : consanguinité des couples et renouvellement des reproducteurs."""
from dataclasses import dataclass
from datetime import date, timedelta

from app.domain.lapin import SexeLapin, StatutLapin
from app.domain.rules import DEFAULT_RULES, ElevageRules

_STATUTS_REPRODUCTEURS = {
    StatutLapin.VIDE,
    StatutLapin.GESTANTE,
    StatutLapin.ALLAITANTE,
    StatutLapin.REPRODUCTEUR,
}


@dataclass(frozen=True)
class LapinPedigree:
    id: str
    code: str
    nom: str | None
    sexe: SexeLapin
    race: str | None
    couleur: str | None
    date_naissance: date | None
    mere_id: str | None
    pere_id: str | None
    statut: StatutLapin
    actif: bool


@dataclass(frozen=True)
class CompatibiliteCouple:
    femelle_id: str
    femelle_code: str
    male_id: str
    male_code: str
    compatible: bool
    taux_consanguinite: float
    niveau: str  # "compatible" | "risque_modere" | "consanguin"
    motif: str
    ancetres_communs: tuple[str, ...]


@dataclass(frozen=True)
class ReleveCroisable:
    id: str
    code: str
    nom: str | None
    sexe: str
    race: str | None
    couleur: str | None
    statut: str
    date_naissance: date | None
    age_jours: int | None
    date_maturite_repro: date | None
    pret_reproduction: bool
    partenaires_compatibles: tuple[str, ...]


@dataclass(frozen=True)
class RecommandationRenouvellement:
    reproducteur_id: str
    code: str
    sexe: str
    race: str | None
    couleur: str | None
    age_mois: int | None
    nb_portees: int
    nb_partenaires_compatibles: int
    priorite: str  # "ok" | "anticiper" | "prioritaire"
    raison: str
    descendants_croisables: tuple[str, ...]
    conseil_externe: str | None


@dataclass(frozen=True)
class AnalyseConsanguinite:
    couples_actuels: tuple[CompatibiliteCouple, ...]
    recommandations: tuple[RecommandationRenouvellement, ...]
    releve_croisable: tuple[ReleveCroisable, ...]


def _collecter_chemins_ancetres(
    start_id: str,
    by_id: dict[str, LapinPedigree],
    max_generations: int,
) -> dict[str, list[tuple[str, ...]]]:
    """Retourne {ancetre_id: [chemin depuis start jusqu'à ancetre]} sans cycles."""
    chemins: dict[str, list[tuple[str, ...]]] = {start_id: [(start_id,)]}
    file_attente: list[tuple[str, tuple[str, ...]]] = [(start_id, (start_id,))]

    while file_attente:
        courant_id, chemin = file_attente.pop(0)
        profondeur = len(chemin) - 1
        if profondeur >= max_generations:
            continue
        lapin = by_id.get(courant_id)
        if lapin is None:
            continue
        for parent_id in (lapin.mere_id, lapin.pere_id):
            if parent_id and parent_id in by_id and parent_id not in chemin:
                nouveau_chemin = chemin + (parent_id,)
                chemins.setdefault(parent_id, []).append(nouveau_chemin)
                file_attente.append((parent_id, nouveau_chemin))
    return chemins


def _formater_motif(
    femelle: LapinPedigree,
    male: LapinPedigree,
    ancetres_ids: list[str],
    taux: float,
    by_id: dict[str, LapinPedigree],
    max_generations: int,
) -> str:
    if taux == 0.0:
        return f"Aucun ancêtre commun sur {max_generations} générations"
    pct = round(taux * 100, 1)
    if femelle.id in ancetres_ids or male.id in ancetres_ids:
        return f"Parent / descendant direct ({pct:g}%)"
    if (
        femelle.mere_id
        and femelle.pere_id
        and femelle.mere_id == male.mere_id
        and femelle.pere_id == male.pere_id
    ):
        return f"Frère et sœur — mêmes parents ({pct:g}%)"
    if femelle.mere_id and femelle.mere_id == male.mere_id:
        mere_code = by_id[femelle.mere_id].code if femelle.mere_id in by_id else "?"
        return f"Demi-frère / demi-sœur — même mère {mere_code} ({pct:g}%)"
    if femelle.pere_id and femelle.pere_id == male.pere_id:
        pere_code = by_id[femelle.pere_id].code if femelle.pere_id in by_id else "?"
        return f"Demi-frère / demi-sœur — même père {pere_code} ({pct:g}%)"
    codes = ", ".join(by_id[aid].code for aid in ancetres_ids if aid in by_id)
    return f"Ancêtre(s) commun(s) : {codes} ({pct:g}%)"


def analyser_compatibilite(
    femelle: LapinPedigree,
    male: LapinPedigree,
    by_id: dict[str, LapinPedigree],
    max_generations: int = 4,
) -> CompatibiliteCouple:
    """Évalue la consanguinité potentielle d'un couple via les chemins de Wright."""
    if femelle.id == male.id:
        return CompatibiliteCouple(
            femelle_id=femelle.id,
            femelle_code=femelle.code,
            male_id=male.id,
            male_code=male.code,
            compatible=False,
            taux_consanguinite=1.0,
            niveau="consanguin",
            motif="Même individu",
            ancetres_communs=(femelle.code,),
        )

    chemins_f = _collecter_chemins_ancetres(femelle.id, by_id, max_generations)
    chemins_m = _collecter_chemins_ancetres(male.id, by_id, max_generations)

    communs = set(chemins_f.keys()) & set(chemins_m.keys())
    taux_brut = 0.0
    ancetres_retenus: list[str] = []

    for anc_id in communs:
        contribution = 0.0
        for cf in chemins_f[anc_id]:
            set_f = set(cf)
            for cm in chemins_m[anc_id]:
                # Chemins indépendants ne se recoupant qu'à l'ancêtre commun
                if set_f & set(cm) == {anc_id}:
                    n1 = len(cf) - 1
                    n2 = len(cm) - 1
                    contribution += 0.5 ** (n1 + n2 + 1)
        if contribution > 0:
            taux_brut += contribution
            ancetres_retenus.append(anc_id)

    taux = round(min(1.0, taux_brut), 4)
    if taux == 0.0:
        niveau = "compatible"
        compatible = True
    elif taux >= 0.125:
        niveau = "consanguin"
        compatible = False
    else:
        niveau = "risque_modere"
        compatible = False

    ancetres_retenus.sort(
        key=lambda aid: (
            min(len(c) for c in chemins_f[aid]) + min(len(c) for c in chemins_m[aid]),
            by_id[aid].code if aid in by_id else aid,
        )
    )
    motif = _formater_motif(femelle, male, ancetres_retenus, taux, by_id, max_generations)
    codes_communs = tuple(by_id[aid].code for aid in ancetres_retenus if aid in by_id)

    return CompatibiliteCouple(
        femelle_id=femelle.id,
        femelle_code=femelle.code,
        male_id=male.id,
        male_code=male.code,
        compatible=compatible,
        taux_consanguinite=taux,
        niveau=niveau,
        motif=motif,
        ancetres_communs=codes_communs,
    )


def analyser_renouvellement(
    lapins: list[LapinPedigree],
    nb_portees_par_lapin: dict[str, int],
    today: date,
    rules: ElevageRules = DEFAULT_RULES,
) -> AnalyseConsanguinite:
    """Analyse les couples actuels, la relève disponible et propose des renouvellements."""
    by_id = {lap.id: lap for lap in lapins}
    actifs = [lap for lap in lapins if lap.actif]

    repro_femelles = [
        lap
        for lap in actifs
        if lap.sexe == SexeLapin.FEMELLE and lap.statut in _STATUTS_REPRODUCTEURS
    ]
    repro_males = [
        lap
        for lap in actifs
        if lap.sexe == SexeLapin.MALE and lap.statut in _STATUTS_REPRODUCTEURS
    ]

    couples_actuels: list[CompatibiliteCouple] = []
    for f in repro_femelles:
        for m in repro_males:
            couples_actuels.append(analyser_compatibilite(f, m, by_id))

    candidats_releve = [
        lap
        for lap in actifs
        if lap.sexe in {SexeLapin.FEMELLE, SexeLapin.MALE}
        and (
            lap.statut == StatutLapin.ENGRAISSEMENT
            or (
                lap.statut in _STATUTS_REPRODUCTEURS
                and (lap.mere_id is not None or lap.pere_id is not None)
                and nb_portees_par_lapin.get(lap.id, 0) == 0
            )
        )
    ]

    maturite_jours = rules.reproduction_min_mois * 30
    releve_out: list[ReleveCroisable] = []
    compat_par_candidat: dict[str, tuple[str, ...]] = {}

    for cand in candidats_releve:
        partenaires: list[str] = []
        if cand.sexe == SexeLapin.FEMELLE:
            for m in repro_males:
                if m.id != cand.id and analyser_compatibilite(cand, m, by_id).compatible:
                    partenaires.append(m.code)
        else:
            for f in repro_femelles:
                if f.id != cand.id and analyser_compatibilite(f, cand, by_id).compatible:
                    partenaires.append(f.code)

        compat_par_candidat[cand.id] = tuple(partenaires)
        age_jours = (today - cand.date_naissance).days if cand.date_naissance else None
        date_maturite = (
            cand.date_naissance + timedelta(days=maturite_jours)
            if cand.date_naissance
            else None
        )
        pret = age_jours is not None and age_jours >= maturite_jours
        releve_out.append(
            ReleveCroisable(
                id=cand.id,
                code=cand.code,
                nom=cand.nom,
                sexe=cand.sexe.value,
                race=cand.race,
                couleur=cand.couleur,
                statut=cand.statut.value,
                date_naissance=cand.date_naissance,
                age_jours=age_jours,
                date_maturite_repro=date_maturite,
                pret_reproduction=pret,
                partenaires_compatibles=tuple(partenaires),
            )
        )

    recommandations: list[RecommandationRenouvellement] = []
    for rep in [*repro_males, *repro_femelles]:
        age_mois = (
            max(0, (today - rep.date_naissance).days // 30)
            if rep.date_naissance
            else None
        )
        nb_portees = nb_portees_par_lapin.get(rep.id, 0)
        if rep.sexe == SexeLapin.MALE:
            nb_compat = sum(
                1 for c in couples_actuels if c.male_id == rep.id and c.compatible
            )
            opposes = repro_femelles
        else:
            nb_compat = sum(
                1 for c in couples_actuels if c.femelle_id == rep.id and c.compatible
            )
            opposes = repro_males

        # Descendants du même sexe pouvant remplacer `rep` et se croiser avec le cheptel
        desc_croisables: list[str] = []
        for cand in candidats_releve:
            if cand.id == rep.id or cand.sexe != rep.sexe:
                continue
            partenaires = compat_par_candidat.get(cand.id, ())
            if partenaires:
                desc_croisables.append(
                    f"{cand.code} (croisable avec {', '.join(partenaires)})"
                )

        filles_du_male = [
            c for c in candidats_releve if c.sexe == SexeLapin.FEMELLE and c.pere_id == rep.id
        ]

        priorite = "ok"
        raison = "Reproducteur actif avec accouplements non consanguins disponibles."
        conseil_externe: str | None = None

        if opposes and nb_compat == 0:
            priorite = "prioritaire"
            raison = (
                "Aucun partenaire actif compatible sans consanguinité dans l'élevage actuel."
            )
        elif age_mois is not None and age_mois >= 36:
            priorite = "prioritaire"
            raison = f"Âge avancé ({age_mois} mois ≥ 36 mois) : renouvellement conseillé."
        elif age_mois is not None and age_mois >= 24:
            priorite = "anticiper"
            raison = f"Reproducteur de {age_mois} mois : anticiper la relève."
        elif rep.sexe == SexeLapin.MALE and len(repro_males) == 1 and filles_du_male:
            priorite = "anticiper"
            raison = (
                f"Mâle unique père de {len(filles_du_male)} jeune(s) femelle(s) : "
                "pour garder ses filles comme reproductrices, il faudra renouveler le mâle."
            )

        if priorite != "ok" and not desc_croisables:
            cible = (
                "un nouveau mâle extérieur"
                if rep.sexe == SexeLapin.MALE
                else "une nouvelle femelle extérieure"
            )
            conseil_externe = (
                f"Aucun descendant actuel ne peut remplacer {rep.code} sans consanguinité : "
                f"prévoir l'introduction d'{cible} non apparenté(e)."
            )

        recommandations.append(
            RecommandationRenouvellement(
                reproducteur_id=rep.id,
                code=rep.code,
                sexe=rep.sexe.value,
                race=rep.race,
                couleur=rep.couleur,
                age_mois=age_mois,
                nb_portees=nb_portees,
                nb_partenaires_compatibles=nb_compat,
                priorite=priorite,
                raison=raison,
                descendants_croisables=tuple(desc_croisables),
                conseil_externe=conseil_externe,
            )
        )

    return AnalyseConsanguinite(
        couples_actuels=tuple(couples_actuels),
        recommandations=tuple(recommandations),
        releve_croisable=tuple(releve_out),
    )
