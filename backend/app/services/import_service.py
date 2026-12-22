import uuid
from datetime import date, timedelta
from decimal import Decimal
from io import BytesIO
from zipfile import BadZipFile

from fastapi import HTTPException, UploadFile, status
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.utils.exceptions import InvalidFileException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.domain.import_excel import (
    clean_code,
    map_type_depense,
    normalize_header,
    parse_bool_fr,
    parse_excel_date,
    parse_int_or_zero,
    parse_montant,
    parse_sexe,
    parse_statut,
)
from app.domain.lapin import SexeLapin, StatutLapin
from app.domain.reproduction import (
    date_mise_bas_estimee,
    date_palpation_estimee,
    date_sevrage,
    date_vente,
)
from app.models import Depense, Lapin, MiseBas, Palpation, Portee, Saillie
from app.repositories import depense_repo, lapin_repo, reproduction_repo
from app.schemas.import_excel import ImportAvertissementOut, ImportReportOut
from app.services import engraissement_service, parametre_service

_HEADER_FILL = PatternFill(start_color="9A4712", end_color="9A4712", fill_type="solid")
_HEADER_FONT = Font(color="FFFDFB", bold=True)
_ZIP_MAGIC = b"PK\x03\x04"


def _style_sheet(ws) -> None:
    for cell in ws[1]:
        cell.fill = _HEADER_FILL
        cell.font = _HEADER_FONT
    ws.freeze_panes = "A2"
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        max_len = max((len(str(cell.value or "")) for cell in col), default=10)
        ws.column_dimensions[col_letter].width = min(max(max_len + 3, 14), 42)


def build_import_template_bytes() -> bytes:
    """Génère un classeur .xlsx modèle prêt à être rempli et ré-importé."""
    wb = Workbook()

    ws_notice = wb.active
    ws_notice.title = "Mode d'emploi"
    ws_notice.append(["Feuille", "Rôle", "Champs obligatoires"])
    ws_notice.append(
        [
            "Lapins",
            "Fiches reproducteurs et sujets (Sexe : femelle, male ou inconnu)",
            "Code, Sexe",
        ]
    )
    ws_notice.append(
        ["Saillis", "Accouplements, palpations J+12 et suivi", "Femelle, Male, Date sailli"]
    )
    ws_notice.append(
        [
            "Mises bas",
            "Naissances, portées et génération auto des lapereaux",
            "Femelle, Date mise bas, Nbre petits",
        ]
    )
    ws_notice.append(
        [
            "Engraissement",
            "Suivi et compléments des jeunes lapereaux (sexe, couleur, statut)",
            "Code (optionnel si déjà créés par Mises bas)",
        ]
    )
    ws_notice.append(["Dépenses", "Achats et frais", "Libelle, Montant, Date, Type"])
    ws_notice.append(
        [
            "Note",
            "Format dates : JJ/MM/AAAA ou AAAA-MM-JJ. Ne pas laisser de formules à 1900.",
            "Les mises bas génèrent automatiquement les fiches lapereaux en engraissement.",
        ]
    )
    _style_sheet(ws_notice)

    ws_lap = wb.create_sheet("Lapins")
    ws_lap.append(
        ["Code", "Nom", "Sexe", "Race", "Couleur", "Date naissance", "Statut", "Mère", "Père"]
    )
    ws_lap.append(
        ["A1", "Blanche", "femelle", "Hyla", "Blanche", date(2026, 1, 15), "vide", "", ""]
    )
    ws_lap.append(
        [
            "M1",
            "Hercule",
            "male",
            "Hyla",
            "Blanc",
            date(2026, 1, 10),
            "reproducteur",
            "",
            "",
        ]
    )
    _style_sheet(ws_lap)

    ws_sai = wb.create_sheet("Saillis")
    ws_sai.append(
        [
            "Male",
            "Couleure M",
            "Femelle",
            "Couleure F",
            "Date sailli",
            "Palpation prévue",
            "Date palpation",
            "Palpation positive",
            "Mise bas estimée",
            "Mise bas effective",
        ]
    )
    ws_sai.append(
        [
            "M1",
            "Blanc",
            "A1",
            "Blanche",
            date(2026, 10, 18),
            date_palpation_estimee(date(2026, 10, 18)),
            date(2026, 10, 30),
            "Oui",
            date(2026, 11, 17),
            "",
        ]
    )
    _style_sheet(ws_sai)

    ws_mb = wb.create_sheet("Mises bas")
    ws_mb.append(
        [
            "Femelle",
            "Male",
            "Couleure",
            "Date mise bas",
            "Nbre petits",
            "Nbre petits mort",
            "Nbre Male",
            "Nbre Femelle",
            "Date sevrage effectif",
            "Morts maternite",
            "Morts engraissement",
        ]
    )
    ws_mb.append(["A1", "M1", "Blanche", date(2026, 11, 17), 8, 1, 4, 3, "", 0, 0])
    _style_sheet(ws_mb)

    ws_eng = wb.create_sheet("Engraissement")
    ws_eng.append(
        ["Code", "Nom", "Sexe", "Race", "Couleur", "Date naissance", "Mère", "Père", "Statut"]
    )
    ws_eng.append(
        [
            "A1-261117-M1",
            "Jeune 1",
            "male",
            "Hyla",
            "Blanc",
            date(2026, 11, 17),
            "A1",
            "M1",
            "engraissement",
        ]
    )
    _style_sheet(ws_eng)

    ws_dep = wb.create_sheet("Dépenses")
    ws_dep.append(["Libelle", "Montant", "Date", "Type"])
    ws_dep.append(["Granulés 25 kg", 4500, date(2026, 11, 26), "alimentation"])
    _style_sheet(ws_dep)

    output = BytesIO()
    wb.save(output)
    return output.getvalue()


def _find_sheet(wb, *candidates: str):
    by_norm = {normalize_header(name): name for name in wb.sheetnames}
    for cand in candidates:
        key = normalize_header(cand)
        if key in by_norm:
            return wb[by_norm[key]]
    return None


def _iter_dict_rows(ws):
    rows = ws.iter_rows(values_only=True)
    header_row = next(rows, None)
    if not header_row:
        return
    headers = [normalize_header(h) for h in header_row]
    for idx, row in enumerate(rows, start=2):
        if row is None or all(cell is None or str(cell).strip() == "" for cell in row):
            continue
        mapped = {}
        for col_idx, col_name in enumerate(headers):
            if col_name and col_idx < len(row):
                mapped[col_name] = row[col_idx]
        yield idx, mapped


def _pick(row: dict, *keys: str) -> object:
    for k in keys:
        norm = normalize_header(k)
        if norm in row and row[norm] is not None and str(row[norm]).strip() != "":
            return row[norm]
    return None


def _get_or_create_lapin(
    db: Session,
    elevage_id: uuid.UUID,
    by_code: dict[str, Lapin],
    *,
    code: str,
    sexe: SexeLapin,
    couleur: str | None = None,
    nom: str | None = None,
    race: str | None = None,
    date_naissance: date | None = None,
    statut: StatutLapin | None = None,
    enrich_existing: bool = False,
) -> tuple[Lapin, bool]:
    existing = by_code.get(code.lower())
    if existing is not None:
        if couleur and (enrich_existing or not existing.couleur):
            existing.couleur = couleur
        if enrich_existing:
            if nom and not existing.nom:
                existing.nom = nom
            if race and not existing.race:
                existing.race = race
            if date_naissance and not existing.date_naissance:
                existing.date_naissance = date_naissance
            if existing.sexe == SexeLapin.INCONNU.value and sexe != SexeLapin.INCONNU:
                existing.sexe = sexe.value
        return existing, False

    if statut is not None:
        resolved_statut = statut
    elif sexe == SexeLapin.MALE:
        resolved_statut = StatutLapin.REPRODUCTEUR
    elif sexe == SexeLapin.INCONNU:
        resolved_statut = StatutLapin.ENGRAISSEMENT
    else:
        resolved_statut = StatutLapin.VIDE
    lapin = Lapin(
        elevage_id=elevage_id,
        code=code,
        nom=nom,
        sexe=sexe.value,
        race=race,
        couleur=couleur,
        date_naissance=date_naissance,
        statut=resolved_statut.value,
    )
    lapin_repo.create_lapin(db, lapin)
    by_code[code.lower()] = lapin
    return lapin, True


async def import_excel_for_admin(
    db: Session,
    elevage_id: uuid.UUID,
    file: UploadFile,
    settings: Settings,
) -> ImportReportOut:
    """Importe un fichier .xlsx (modèle ou Suivie_lapin.xlsx) pour un élevage."""
    raw = await file.read(settings.max_upload_bytes + 1)
    if not raw:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Fichier Excel vide")
    if len(raw) > settings.max_upload_bytes:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE,
            f"Fichier trop volumineux (max {settings.max_upload_bytes // (1024 * 1024)} Mio)",
        )
    if not raw.startswith(_ZIP_MAGIC):
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            "Format invalide : un fichier .xlsx valide est requis",
        )

    try:
        wb = load_workbook(BytesIO(raw), read_only=True, data_only=True)
    except (BadZipFile, InvalidFileException, OSError, ValueError):
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            "Fichier .xlsx illisible ou corrompu",
        ) from None

    rules = parametre_service.get_rules_for_elevage(db, elevage_id)
    existing_lapins = lapin_repo.list_lapins(db, elevage_id)
    by_code: dict[str, Lapin] = {lap.code.lower(): lap for lap in existing_lapins}

    avertissements: list[ImportAvertissementOut] = []
    counts = {
        "lapins_crees": 0,
        "lapereaux_crees": 0,
        "saillies_crees": 0,
        "palpations_crees": 0,
        "mises_bas_crees": 0,
        "depenses_crees": 0,
        "lignes_ignorees": 0,
    }

    try:
        # 1. Feuille Lapins (optionnelle)
        ws_lap = _find_sheet(wb, "Lapins", "Lapin")
        pending_parents: list[tuple[Lapin, str | None, str | None]] = []
        if ws_lap is not None:
            for line_no, row in _iter_dict_rows(ws_lap):
                code = clean_code(_pick(row, "code"))
                if not code:
                    counts["lignes_ignorees"] += 1
                    continue
                sexe = parse_sexe(_pick(row, "sexe"))
                statut = parse_statut(_pick(row, "statut"), sexe)
                lapin, created = _get_or_create_lapin(
                    db,
                    elevage_id,
                    by_code,
                    code=code,
                    sexe=sexe,
                    nom=clean_code(_pick(row, "nom")),
                    race=clean_code(_pick(row, "race")),
                    couleur=clean_code(_pick(row, "couleur", "couleure")),
                    date_naissance=parse_excel_date(_pick(row, "date naissance", "naissance")),
                    statut=statut,
                )
                if created:
                    counts["lapins_crees"] += 1
                mere_code = clean_code(_pick(row, "mere"))
                pere_code = clean_code(_pick(row, "pere"))
                if mere_code or pere_code:
                    pending_parents.append((lapin, mere_code, pere_code))
                if _pick(row, "date naissance", "naissance") and not lapin.date_naissance:
                    avertissements.append(
                        ImportAvertissementOut(
                            feuille=ws_lap.title,
                            ligne=line_no,
                            message=f"Date de naissance ignorée pour {code} (format ou année 1900)",
                        )
                    )

            for lapin, mere_code, pere_code in pending_parents:
                if mere_code and mere_code.lower() in by_code:
                    mere = by_code[mere_code.lower()]
                    if mere.id != lapin.id and mere.sexe == SexeLapin.FEMELLE.value:
                        lapin.mere_id = mere.id
                if pere_code and pere_code.lower() in by_code:
                    pere = by_code[pere_code.lower()]
                    if pere.id != lapin.id and pere.sexe == SexeLapin.MALE.value:
                        lapin.pere_id = pere.id

        # 2. Feuille Saillis
        existing_saillies = reproduction_repo.list_saillies(db, elevage_id)
        saillies_keys = {(s.femelle_id, s.male_id, s.date_saillie): s for s in existing_saillies}
        existing_palps = {
            p.saillie_id: p for p in reproduction_repo.list_palpations_in_elevage(db, elevage_id)
        }
        existing_mbs = {
            m.saillie_id: m for m in reproduction_repo.list_mises_bas_in_elevage(db, elevage_id)
        }

        ws_sai = _find_sheet(wb, "Saillis", "Saillies", "Saillie")
        if ws_sai is not None:
            for line_no, row in _iter_dict_rows(ws_sai):
                fem_code = clean_code(_pick(row, "femelle"))
                male_code = clean_code(_pick(row, "male"))
                d_saillie = parse_excel_date(_pick(row, "date sailli", "date saillie"))
                if not fem_code or not male_code or d_saillie is None:
                    counts["lignes_ignorees"] += 1
                    continue

                fem_coul = clean_code(_pick(row, "couleure f", "couleur f", "couleur femelle"))
                male_coul = clean_code(_pick(row, "couleure m", "couleur m", "couleur male"))

                femelle, fem_created = _get_or_create_lapin(
                    db, elevage_id, by_code, code=fem_code, sexe=SexeLapin.FEMELLE, couleur=fem_coul
                )
                if fem_created:
                    counts["lapins_crees"] += 1
                male, male_created = _get_or_create_lapin(
                    db, elevage_id, by_code, code=male_code, sexe=SexeLapin.MALE, couleur=male_coul
                )
                if male_created:
                    counts["lapins_crees"] += 1

                s_key = (femelle.id, male.id, d_saillie)
                saillie = saillies_keys.get(s_key)
                if saillie is None:
                    d_estimee = parse_excel_date(
                        _pick(row, "estimation date mise bas", "mise bas estimee")
                    ) or date_mise_bas_estimee(d_saillie, rules)
                    saillie = Saillie(
                        elevage_id=elevage_id,
                        femelle_id=femelle.id,
                        male_id=male.id,
                        date_saillie=d_saillie,
                        mise_bas_estimee=d_estimee,
                    )
                    reproduction_repo.create_saillie(db, saillie)
                    saillies_keys[s_key] = saillie
                    existing_saillies.append(saillie)
                    counts["saillies_crees"] += 1

                palp_val = parse_bool_fr(_pick(row, "palpation positive", "palpation"))
                if palp_val is not None and saillie.id not in existing_palps:
                    d_palp = parse_excel_date(_pick(row, "date palpation")) or (
                        d_saillie + timedelta(days=12)
                    )
                    palp = Palpation(
                        elevage_id=elevage_id,
                        saillie_id=saillie.id,
                        date=d_palp,
                        positive=palp_val,
                    )
                    reproduction_repo.create_palpation(db, palp)
                    existing_palps[saillie.id] = palp
                    counts["palpations_crees"] += 1
                    if palp_val and femelle.statut == StatutLapin.VIDE.value:
                        femelle.statut = StatutLapin.GESTANTE.value

                d_mb_eff = parse_excel_date(_pick(row, "mise bas effective"))
                if d_mb_eff is not None and saillie.id not in existing_mbs:
                    avertissements.append(
                        ImportAvertissementOut(
                            feuille=ws_sai.title,
                            ligne=line_no,
                            message=(
                                f"Mise bas effective ({d_mb_eff}) notée dans Saillis pour "
                                f"{fem_code} : vérifiez la correspondance dans Mises bas."
                            ),
                        )
                    )

        # 3. Feuille Mises bas
        portees_by_femelle_date: dict[tuple[uuid.UUID, date], Portee] = {}
        ws_mb = _find_sheet(wb, "Mises bas", "Mise bas")
        if ws_mb is not None:
            mb_existing_pairs = {
                (s.femelle_id, mb.date)
                for mb in existing_mbs.values()
                for s in existing_saillies
                if s.id == mb.saillie_id
            }
            for line_no, row in _iter_dict_rows(ws_mb):
                fem_code = clean_code(_pick(row, "femelle"))
                d_mb = parse_excel_date(_pick(row, "date mise bas", "date"))
                if not fem_code or d_mb is None:
                    counts["lignes_ignorees"] += 1
                    continue

                coul_mb = clean_code(_pick(row, "couleure", "couleur"))
                femelle, fem_created = _get_or_create_lapin(
                    db, elevage_id, by_code, code=fem_code, sexe=SexeLapin.FEMELLE, couleur=coul_mb
                )
                if fem_created:
                    counts["lapins_crees"] += 1
                elif coul_mb and femelle.couleur and coul_mb.lower() != femelle.couleur.lower():
                    avertissements.append(
                        ImportAvertissementOut(
                            feuille=ws_mb.title,
                            ligne=line_no,
                            message=(
                                f"Couleur divergente pour {fem_code} : '{coul_mb}' dans Mises bas "
                                f"vs '{femelle.couleur}' conservée sur la fiche."
                            ),
                        )
                    )

                if (femelle.id, d_mb) in mb_existing_pairs:
                    counts["lignes_ignorees"] += 1
                    continue

                male_mb_code = clean_code(_pick(row, "male", "pere"))
                preferred_male: Lapin | None = None
                if male_mb_code:
                    preferred_male, m_created = _get_or_create_lapin(
                        db, elevage_id, by_code, code=male_mb_code, sexe=SexeLapin.MALE
                    )
                    if m_created:
                        counts["lapins_crees"] += 1

                # Chercher une saillie compatible sans mise bas (<= date mise bas)
                ordered_saillies = sorted(
                    existing_saillies, key=lambda x: x.date_saillie, reverse=True
                )
                matching_saillie = next(
                    (
                        s
                        for s in ordered_saillies
                        if s.femelle_id == femelle.id
                        and s.id not in existing_mbs
                        and s.date_saillie <= d_mb
                        and (preferred_male is None or s.male_id == preferred_male.id)
                    ),
                    None,
                )
                if matching_saillie is None and preferred_male is not None:
                    matching_saillie = next(
                        (
                            s
                            for s in ordered_saillies
                            if s.femelle_id == femelle.id
                            and s.id not in existing_mbs
                            and s.date_saillie <= d_mb
                        ),
                        None,
                    )
                if matching_saillie is None:
                    default_male = preferred_male or next(
                        (lap for lap in by_code.values() if lap.sexe == SexeLapin.MALE.value),
                        None,
                    )
                    if default_male is None:
                        default_male, m_created = _get_or_create_lapin(
                            db, elevage_id, by_code, code="M-IMPORT", sexe=SexeLapin.MALE
                        )
                        if m_created:
                            counts["lapins_crees"] += 1
                    inferred_saillie_date = d_mb - timedelta(days=rules.gestation_moyenne_jours)
                    matching_saillie = Saillie(
                        elevage_id=elevage_id,
                        femelle_id=femelle.id,
                        male_id=default_male.id,
                        date_saillie=inferred_saillie_date,
                        mise_bas_estimee=d_mb,
                    )
                    reproduction_repo.create_saillie(db, matching_saillie)
                    existing_saillies.append(matching_saillie)
                    counts["saillies_crees"] += 1
                    avertissements.append(
                        ImportAvertissementOut(
                            feuille=ws_mb.title,
                            ligne=line_no,
                            message=(
                                f"Aucune saillie antérieure trouvée pour {fem_code} ({d_mb}) : "
                                f"saillie déduite au {inferred_saillie_date}."
                            ),
                        )
                    )

                nes = parse_int_or_zero(_pick(row, "nbre petits", "nes"))
                morts_raw = _pick(row, "nbre petits mort", "morts naissance", "morts")
                morts = min(parse_int_or_zero(morts_raw), nes)
                males = parse_int_or_zero(_pick(row, "nbre male", "nes males", "males"))
                femelles_nb = parse_int_or_zero(
                    _pick(row, "nbre femelle", "nes femelles", "femelles")
                )
                if males + femelles_nb > nes:
                    males = 0
                    femelles_nb = 0

                vivants_naissance = max(0, nes - morts)
                morts_mat = min(
                    parse_int_or_zero(_pick(row, "morts maternite", "morts_maternite")),
                    vivants_naissance,
                )
                morts_eng = min(
                    parse_int_or_zero(_pick(row, "morts engraissement", "morts_engraissement")),
                    max(0, vivants_naissance - morts_mat),
                )

                mb = MiseBas(
                    elevage_id=elevage_id,
                    saillie_id=matching_saillie.id,
                    date=d_mb,
                    nes=nes,
                    morts=morts,
                    males=males,
                    femelles=femelles_nb,
                )
                d_sev_eff = parse_excel_date(
                    _pick(row, "date sevrage effectif", "sevrage effectif")
                )
                portee = Portee(
                    elevage_id=elevage_id,
                    mise_bas_id=uuid.uuid4(),
                    date_sevrage=date_sevrage(d_mb, rules),
                    date_vente_prevue=date_vente(d_mb, rules),
                    sevrage_effectif_date=d_sev_eff,
                    effectif_sevre=(
                        max(0, vivants_naissance - morts_mat) if d_sev_eff else None
                    ),
                    morts_maternite=morts_mat,
                    morts_engraissement=morts_eng,
                )
                reproduction_repo.create_mise_bas_et_portee(db, mb, portee)
                existing_mbs[matching_saillie.id] = mb
                mb_existing_pairs.add((femelle.id, d_mb))
                portees_by_femelle_date[(femelle.id, d_mb)] = portee
                counts["mises_bas_crees"] += 1
                if d_sev_eff is None:
                    femelle.statut = StatutLapin.ALLAITANTE.value

                # Génération automatique des lapereaux vivants (en liant d'abord ceux déjà importés)
                deja_lies = [
                    lap
                    for lap in by_code.values()
                    if lap.mere_id == femelle.id and lap.date_naissance == d_mb
                ]
                for lap in deja_lies:
                    if lap.portee_id is None:
                        lap.portee_id = portee.id

                cible_vivants = max(0, vivants_naissance - morts_mat - morts_eng)
                manquants = max(0, cible_vivants - len(deja_lies))
                if manquants > 0:
                    deja_m = sum(1 for lap in deja_lies if lap.sexe == SexeLapin.MALE.value)
                    deja_f = sum(1 for lap in deja_lies if lap.sexe == SexeLapin.FEMELLE.value)
                    nb_m = min(max(0, males - deja_m), manquants)
                    nb_f = min(max(0, femelles_nb - deja_f), max(0, manquants - nb_m))
                    nb_inc = max(0, manquants - nb_m - nb_f)
                    pere = next(
                        (lap for lap in by_code.values() if lap.id == matching_saillie.male_id),
                        None,
                    )
                    created_kits = engraissement_service.creer_lapereaux_pour_portee(
                        db,
                        elevage_id=elevage_id,
                        portee_id=portee.id,
                        mere=femelle,
                        pere=pere,
                        mere_id=femelle.id,
                        pere_id=matching_saillie.male_id,
                        date_naissance=d_mb,
                        nb_males=nb_m,
                        nb_femelles=nb_f,
                        nb_inconnus=nb_inc,
                    )
                    for kit in created_kits:
                        by_code[kit.code.lower()] = kit
                    counts["lapereaux_crees"] += len(created_kits)

        # 4. Feuille Engraissement (optionnelle : crée ou enrichit les jeunes lapereaux)
        ws_eng = _find_sheet(wb, "Engraissement")
        if ws_eng is not None:
            for _line_no, row in _iter_dict_rows(ws_eng):
                code = clean_code(_pick(row, "code"))
                if not code:
                    counts["lignes_ignorees"] += 1
                    continue
                sexe = parse_sexe(_pick(row, "sexe"), default=SexeLapin.INCONNU)
                statut_raw = _pick(row, "statut")
                statut = (
                    parse_statut(statut_raw, sexe) if statut_raw else StatutLapin.ENGRAISSEMENT
                )
                d_naiss = parse_excel_date(_pick(row, "date naissance", "naissance"))
                lapin, created = _get_or_create_lapin(
                    db,
                    elevage_id,
                    by_code,
                    code=code,
                    sexe=sexe,
                    nom=clean_code(_pick(row, "nom")),
                    race=clean_code(_pick(row, "race")),
                    couleur=clean_code(_pick(row, "couleur", "couleure")),
                    date_naissance=d_naiss,
                    statut=statut,
                    enrich_existing=True,
                )
                if created:
                    counts["lapins_crees"] += 1
                mere_code = clean_code(_pick(row, "mere"))
                pere_code = clean_code(_pick(row, "pere"))
                if mere_code and mere_code.lower() in by_code and not lapin.mere_id:
                    mere = by_code[mere_code.lower()]
                    if mere.id != lapin.id and mere.sexe == SexeLapin.FEMELLE.value:
                        lapin.mere_id = mere.id
                if pere_code and pere_code.lower() in by_code and not lapin.pere_id:
                    pere = by_code[pere_code.lower()]
                    if pere.id != lapin.id and pere.sexe == SexeLapin.MALE.value:
                        lapin.pere_id = pere.id
                if lapin.portee_id is None and lapin.mere_id and lapin.date_naissance:
                    pt = portees_by_femelle_date.get((lapin.mere_id, lapin.date_naissance))
                    if pt:
                        lapin.portee_id = pt.id

        # 5. Feuille Dépenses
        ws_dep = _find_sheet(wb, "Dépenses", "Depenses", "Dépense", "Depense")
        if ws_dep is not None:
            existing_deps = {
                (d.date, d.libelle.lower(), float(d.montant))
                for d in db.scalars(select(Depense).where(Depense.elevage_id == elevage_id))
            }
            for line_no, row in _iter_dict_rows(ws_dep):
                libelle = clean_code(_pick(row, "libelle"))
                d_dep = parse_excel_date(_pick(row, "date"))
                montant = parse_montant(_pick(row, "montant"))
                if not libelle or d_dep is None or montant is None:
                    counts["lignes_ignorees"] += 1
                    continue
                if montant <= 0:
                    counts["lignes_ignorees"] += 1
                    avertissements.append(
                        ImportAvertissementOut(
                            feuille=ws_dep.title,
                            ligne=line_no,
                            message=(
                                f"Dépense '{libelle}' ignorée : "
                                f"montant négatif ou nul ({montant})"
                            ),
                        )
                    )
                    continue

                dep_key = (d_dep, libelle.lower(), round(montant, 2))
                if dep_key in existing_deps:
                    counts["lignes_ignorees"] += 1
                    continue

                type_dep = map_type_depense(_pick(row, "type"))
                dep = Depense(
                    elevage_id=elevage_id,
                    libelle=libelle[:150],
                    type=type_dep.value,
                    montant=Decimal(str(round(montant, 2))),
                    date=d_dep,
                )
                depense_repo.create_depense(db, dep)
                existing_deps.add(dep_key)
                counts["depenses_crees"] += 1

        db.commit()
    finally:
        wb.close()

    return ImportReportOut(
        **counts,
        avertissements=avertissements,
    )
