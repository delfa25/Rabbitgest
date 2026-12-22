import uuid
from collections import defaultdict
from dataclasses import asdict
from datetime import date
from io import BytesIO

from fastapi import HTTPException, status
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from sqlalchemy.orm import Session

from app.domain.export_excel import (
    AnomalieCoherence,
    controler_coherence_export,
    sanitize_excel_cell,
)
from app.domain.reproduction import date_palpation_estimee, date_prochaine_saillie
from app.models import ModuleApp, NiveauAcces, Utilisateur
from app.repositories import (
    depense_repo,
    engraissement_repo,
    lapin_repo,
    reproduction_repo,
    utilisateur_repo,
)
from app.schemas.export import AnomalieCoherenceOut, CoherenceReportOut
from app.services import auth_service, parametre_service

_HEADER_FILL = PatternFill(start_color="9A4712", end_color="9A4712", fill_type="solid")
_HEADER_FONT = Font(color="FFFDFB", bold=True)


def _get_user_permissions(db: Session, user: Utilisateur) -> dict[ModuleApp, NiveauAcces]:
    rows = utilisateur_repo.list_permissions_for_user(db, user.id, user.elevage_id)
    return auth_service.build_effective_permissions(user.role, rows)


def _ensure_export_allowed(perms: dict[ModuleApp, NiveauAcces]) -> None:
    data_modules = (
        ModuleApp.LAPINS,
        ModuleApp.REPRODUCTION,
        ModuleApp.ENGRAISSEMENT,
        ModuleApp.VENTES,
        ModuleApp.DEPENSES,
    )
    if all(perms[m] == NiveauAcces.AUCUN for m in data_modules):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Aucun droit de lecture sur les modules à exporter",
        )


def _style_header(ws) -> None:
    for cell in ws[1]:
        cell.fill = _HEADER_FILL
        cell.font = _HEADER_FONT
    ws.freeze_panes = "A2"


def _autofit_columns(ws) -> None:
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        max_len = max((len(str(cell.value or "")) for cell in col), default=10)
        ws.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 45)


def compute_coherence_for_elevage(
    db: Session, elevage_id: uuid.UUID
) -> list[AnomalieCoherence]:
    rules = parametre_service.get_rules_for_elevage(db, elevage_id)
    lapins = lapin_repo.list_lapins(db, elevage_id)
    saillies = reproduction_repo.list_saillies(db, elevage_id)
    mises_bas = reproduction_repo.list_mises_bas_in_elevage(db, elevage_id)
    depenses = depense_repo.list_depenses(db, elevage_id)

    return controler_coherence_export(
        lapins=[
            {
                "id": lap.id,
                "code": lap.code,
                "couleur": lap.couleur,
                "date_naissance": lap.date_naissance,
                "statut": lap.statut,
            }
            for lap in lapins
        ],
        saillies=[
            {
                "id": s.id,
                "femelle_id": s.femelle_id,
                "date_saillie": s.date_saillie,
                "mise_bas_estimee": s.mise_bas_estimee,
            }
            for s in saillies
        ],
        mises_bas=[
            {
                "id": mb.id,
                "saillie_id": mb.saillie_id,
                "date": mb.date,
            }
            for mb in mises_bas
        ],
        depenses=[
            {
                "libelle": d.libelle,
                "montant": float(d.montant),
                "date": d.date,
            }
            for d in depenses
        ],
        rules=rules,
    )


def get_coherence_report(db: Session, user: Utilisateur) -> CoherenceReportOut:
    perms = _get_user_permissions(db, user)
    _ensure_export_allowed(perms)
    anomalies = compute_coherence_for_elevage(db, user.elevage_id)
    erreurs = sum(1 for a in anomalies if a.severite == "erreur")
    avertissements = sum(1 for a in anomalies if a.severite == "avertissement")
    return CoherenceReportOut(
        total_anomalies=len(anomalies),
        erreurs=erreurs,
        avertissements=avertissements,
        anomalies=[
            AnomalieCoherenceOut(
                feuille=a.feuille,
                reference=a.reference,
                severite=a.severite,
                message=a.message,
            )
            for a in anomalies
        ],
    )


def build_excel_bytes(
    db: Session, elevage_id: uuid.UUID, perms: dict[ModuleApp, NiveauAcces] | None = None
) -> bytes:
    """Génère le classeur Suivie_lapin.xlsx en mémoire pour un élevage donné."""
    rules = parametre_service.get_rules_for_elevage(db, elevage_id)
    elevage = utilisateur_repo.get_elevage_by_id(db, elevage_id)
    elevage_nom = elevage.nom if elevage else "Élevage"

    can_lapins = perms is None or perms[ModuleApp.LAPINS] != NiveauAcces.AUCUN
    can_repro = perms is None or perms[ModuleApp.REPRODUCTION] != NiveauAcces.AUCUN
    can_engraiss = perms is None or perms[ModuleApp.ENGRAISSEMENT] != NiveauAcces.AUCUN
    can_depenses = perms is None or perms[ModuleApp.DEPENSES] != NiveauAcces.AUCUN
    can_ventes = perms is None or perms[ModuleApp.VENTES] != NiveauAcces.AUCUN

    lapins = lapin_repo.list_lapins(db, elevage_id)
    lapins_by_id = {lap.id: lap for lap in lapins}
    saillies = reproduction_repo.list_saillies(db, elevage_id)
    saillies_by_id = {s.id: s for s in saillies}
    palpations = {
        p.saillie_id: p for p in reproduction_repo.list_palpations_in_elevage(db, elevage_id)
    }
    mises_bas = reproduction_repo.list_mises_bas_in_elevage(db, elevage_id)
    mises_bas_by_saillie = {mb.saillie_id: mb for mb in mises_bas}
    portees = engraissement_repo.list_portees(db, elevage_id)
    portees_by_mb = {pt.mise_bas_id: pt for pt in portees}
    portees_by_id = {pt.id: pt for pt in portees}
    pesees_by_portee: dict[uuid.UUID, list] = defaultdict(list)
    for pesee in engraissement_repo.list_pesees(db, elevage_id):
        pesees_by_portee[pesee.portee_id].append(pesee)

    ventes = engraissement_repo.list_ventes(db, elevage_id)
    vendus_by_portee: dict[uuid.UUID, int] = defaultdict(int)
    for v in ventes:
        vendus_by_portee[v.portee_id] += v.quantite

    anomalies = compute_coherence_for_elevage(db, elevage_id)

    wb = Workbook()

    # 1. Feuille Paramètres & Indicateurs + Contrôle de cohérence
    ws_rules = wb.active
    ws_rules.title = "Paramètres & KPI"
    ws_rules.append(["Paramètre", "Valeur", "Description / Règle"])
    for cle, val in asdict(rules).items():
        desc = f"Élevage : {sanitize_excel_cell(elevage_nom)}"
        if cle in {"ration_engraissement_min_g", "ration_engraissement_max_g"}:
            desc = f"{desc} (base pour 4 lapereaux, g/j)"
        ws_rules.append([cle, val, desc])

    ws_rules.append([])
    ws_rules.append(["Indicateur métier (définition officielle)", "Valeur"])
    if can_repro:
        total_s = len(saillies)
        palp_pos = sum(1 for p in palpations.values() if p.positive)
        total_mb = len(mises_bas)
        fert = round((palp_pos / total_s) * 100, 1) if total_s else 0.0
        fecond = round((total_mb / palp_pos) * 100, 1) if palp_pos else 0.0
        ws_rules.append(["Fertilité = palpations positives ÷ femelles saillies (%)", fert])
        ws_rules.append(["Fécondité = mises bas effectives ÷ palpations positives (%)", fecond])

    ws_rules.append([])
    ws_rules.append(
        ["Contrôle de cohérence (couleurs, dates, montants)", "Sévérité", "Détail"]
    )
    if not anomalies:
        ws_rules.append(["OK", "info", "Aucune anomalie détectée"])
    else:
        for a in anomalies:
            ws_rules.append(
                [
                    f"{a.feuille} / {sanitize_excel_cell(a.reference)}",
                    a.severite,
                    sanitize_excel_cell(a.message),
                ]
            )
    _style_header(ws_rules)
    _autofit_columns(ws_rules)

    # 2. Feuille Lapins
    if can_lapins:
        ws_lap = wb.create_sheet("Lapins")
        ws_lap.append(
            [
                "Code",
                "Nom",
                "Sexe",
                "Race",
                "Couleur",
                "Naissance",
                "Statut",
                "Mère",
                "Père",
                "Actif",
            ]
        )
        for lap in lapins:
            mere = lapins_by_id.get(lap.mere_id) if lap.mere_id else None
            pere = lapins_by_id.get(lap.pere_id) if lap.pere_id else None
            ws_lap.append(
                [
                    sanitize_excel_cell(lap.code),
                    sanitize_excel_cell(lap.nom),
                    "À sexer" if lap.sexe == "inconnu" else lap.sexe,
                    sanitize_excel_cell(lap.race),
                    sanitize_excel_cell(lap.couleur),
                    lap.date_naissance,
                    lap.statut,
                    sanitize_excel_cell(mere.code if mere else ""),
                    sanitize_excel_cell(pere.code if pere else ""),
                    "Oui" if lap.actif else "Non",
                ]
            )
        _style_header(ws_lap)
        _autofit_columns(ws_lap)

    # 3. Feuille Saillis (couleur source unique depuis lapin)
    if can_repro:
        ws_sai = wb.create_sheet("Saillis")
        ws_sai.append(
            [
                "Femelle",
                "Couleur",
                "Mâle",
                "Date saillie",
                "Palpation prévue",
                "Mise bas estimée",
                "Date palpation",
                "Palpation positive",
                "Mise bas réelle",
            ]
        )
        for s in saillies:
            femelle = lapins_by_id.get(s.femelle_id)
            male = lapins_by_id.get(s.male_id)
            palp = palpations.get(s.id)
            mb = mises_bas_by_saillie.get(s.id)
            ws_sai.append(
                [
                    sanitize_excel_cell(femelle.code if femelle else "?"),
                    sanitize_excel_cell(femelle.couleur if femelle else ""),
                    sanitize_excel_cell(male.code if male else "?"),
                    s.date_saillie,
                    date_palpation_estimee(s.date_saillie),
                    s.mise_bas_estimee,
                    palp.date if palp else None,
                    ("Oui" if palp.positive else "Non") if palp else "",
                    mb.date if mb else None,
                ]
            )
        _style_header(ws_sai)
        _autofit_columns(ws_sai)

        # 4. Feuille Mises bas (même couleur que Saillis + dates calculées protégées)
        ws_mb = wb.create_sheet("Mises bas")
        ws_mb.append(
            [
                "Femelle",
                "Couleur",
                "Mâle",
                "Date saillie",
                "Mise bas estimée",
                "Date mise bas",
                "Nés",
                "Morts naissance",
                "Vivants",
                "Nés mâles",
                "Nés femelles",
                "Prochaine saillie",
                "Sevrage prévu",
                "Sevrage effectif",
                "Morts maternité",
                "Sevrés",
                "Vente prévue",
                "Morts engraissement",
                "Vendus",
                "Disponibles",
            ]
        )
        for idx, mb in enumerate(mises_bas, start=2):
            s = saillies_by_id.get(mb.saillie_id)
            femelle = lapins_by_id.get(s.femelle_id) if s else None
            male = lapins_by_id.get(s.male_id) if s else None
            pt = portees_by_mb.get(mb.id)
            vendus = vendus_by_portee[pt.id] if pt else 0
            vivants_formula = f"=IFERROR(MAX(0,G{idx}-H{idx}),0)"
            dispo_formula = f"=IFERROR(MAX(0,I{idx}-O{idx}-R{idx}-S{idx}),0)"
            ws_mb.append(
                [
                    sanitize_excel_cell(femelle.code if femelle else "?"),
                    sanitize_excel_cell(femelle.couleur if femelle else ""),
                    sanitize_excel_cell(male.code if male else "?"),
                    s.date_saillie if s else None,
                    s.mise_bas_estimee if s else None,
                    mb.date,
                    mb.nes,
                    mb.morts,
                    vivants_formula,
                    mb.males,
                    mb.femelles,
                    date_prochaine_saillie(mb.date, rules),
                    pt.date_sevrage if pt else None,
                    pt.sevrage_effectif_date if (pt and can_engraiss) else None,
                    pt.morts_maternite if (pt and can_engraiss) else 0,
                    pt.effectif_sevre if (pt and can_engraiss) else None,
                    pt.date_vente_prevue if pt else None,
                    pt.morts_engraissement if (pt and can_engraiss) else 0,
                    vendus if can_ventes else 0,
                    dispo_formula,
                ]
            )
        _style_header(ws_mb)
        _autofit_columns(ws_mb)

    # 5. Feuille Engraissement (liste des petits en engraissement / issus de portées)
    if can_engraiss:
        ws_eng = wb.create_sheet("Engraissement")
        ws_eng.append(
            [
                "Code",
                "Nom",
                "Sexe",
                "Race",
                "Couleur",
                "Date naissance",
                "Âge (jours)",
                "Mère",
                "Père",
                "Sevrage prévu",
                "Sevrage effectif",
                "Vente dès",
                "Dernière pesée lot (g)",
                "Statut",
            ]
        )
        today = date.today()
        jeunes = [
            lap
            for lap in lapins
            if lap.statut == "engraissement" or lap.portee_id is not None
        ]
        for lap in jeunes:
            mere = lapins_by_id.get(lap.mere_id) if lap.mere_id else None
            pere = lapins_by_id.get(lap.pere_id) if lap.pere_id else None
            pt = portees_by_id.get(lap.portee_id) if lap.portee_id else None
            pesees = pesees_by_portee.get(lap.portee_id, []) if lap.portee_id else []
            last_pesee = pesees[-1] if pesees else None
            age_jours = (
                max(0, (today - lap.date_naissance).days) if lap.date_naissance else None
            )
            ws_eng.append(
                [
                    sanitize_excel_cell(lap.code),
                    sanitize_excel_cell(lap.nom),
                    "À sexer" if lap.sexe == "inconnu" else lap.sexe,
                    sanitize_excel_cell(lap.race),
                    sanitize_excel_cell(lap.couleur),
                    lap.date_naissance,
                    age_jours,
                    sanitize_excel_cell(mere.code if mere else ""),
                    sanitize_excel_cell(pere.code if pere else ""),
                    pt.date_sevrage if pt else None,
                    pt.sevrage_effectif_date if pt else None,
                    pt.date_vente_prevue if pt else None,
                    last_pesee.poids_moyen_g if last_pesee else None,
                    lap.statut,
                ]
            )
        _style_header(ws_eng)
        _autofit_columns(ws_eng)

    # 5. Feuille Dépenses
    if can_depenses:
        ws_dep = wb.create_sheet("Dépenses")
        ws_dep.append(["Date", "Type", "Libellé", "Montant"])
        depenses = depense_repo.list_depenses(db, elevage_id)
        for dep in depenses:
            ws_dep.append(
                [
                    dep.date,
                    dep.type,
                    sanitize_excel_cell(dep.libelle),
                    float(dep.montant),
                ]
            )
        if depenses:
            last_row = len(depenses) + 1
            ws_dep.append(["", "", "TOTAL", f"=IFERROR(SUM(D2:D{last_row}),0)"])
        _style_header(ws_dep)
        _autofit_columns(ws_dep)

    # 7. Feuille Ventes
    if can_ventes:
        ws_v = wb.create_sheet("Ventes")
        ws_v.append(["Date", "Femelle", "Portée (mise bas)", "Quantité", "Prix"])
        for v in ventes:
            pt = portees_by_id.get(v.portee_id)
            mb = next((m for m in mises_bas if pt and m.id == pt.mise_bas_id), None)
            s = saillies_by_id.get(mb.saillie_id) if mb else None
            femelle = lapins_by_id.get(s.femelle_id) if s else None
            ws_v.append(
                [
                    v.date,
                    sanitize_excel_cell(femelle.code if femelle else "?"),
                    mb.date if mb else None,
                    v.quantite,
                    float(v.prix),
                ]
            )
        if ventes:
            last_row = len(ventes) + 1
            ws_v.append(
                [
                    "",
                    "TOTAL",
                    "",
                    f"=IFERROR(SUM(D2:D{last_row}),0)",
                    f"=IFERROR(SUM(E2:E{last_row}),0)",
                ]
            )
        _style_header(ws_v)
        _autofit_columns(ws_v)

    output = BytesIO()
    wb.save(output)
    return output.getvalue()


def export_excel_for_user(db: Session, user: Utilisateur) -> bytes:
    perms = _get_user_permissions(db, user)
    _ensure_export_allowed(perms)
    return build_excel_bytes(db, user.elevage_id, perms=perms)
