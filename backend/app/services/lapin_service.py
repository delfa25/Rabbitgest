import uuid
from datetime import date
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.domain.lapin import (
    SexeLapin,
    StatutLapin,
    statut_par_defaut,
    valider_coherence_statut,
    valider_filiation,
)
from app.models import Lapin
from app.repositories import lapin_repo
from app.schemas.lapin import (
    LapinAncetreNode,
    LapinCreateIn,
    LapinGenealogieOut,
    LapinResume,
    LapinUpdateIn,
)
from app.services import photo_service


def _clean_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _load_parent(
    db: Session, parent_id: uuid.UUID | None, elevage_id: uuid.UUID, label: str
) -> Lapin | None:
    if parent_id is None:
        return None
    parent = lapin_repo.get_lapin_by_id(db, parent_id, elevage_id)
    if parent is None:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"{label} introuvable dans cet élevage",
        )
    return parent


def _ensure_no_cycle(
    db: Session, elevage_id: uuid.UUID, target_id: uuid.UUID, parent: Lapin | None
) -> None:
    """Empêche tout cycle généalogique (ex. un lapin ancêtre de lui-même)."""
    frontier = [parent] if parent else []
    visited: set[uuid.UUID] = set()
    while frontier:
        current = frontier.pop()
        if current.id == target_id:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                "Lien de parenté invalide : cycle généalogique détecté",
            )
        if current.id in visited:
            continue
        visited.add(current.id)
        if current.mere_id:
            m = lapin_repo.get_lapin_by_id(db, current.mere_id, elevage_id)
            if m:
                frontier.append(m)
        if current.pere_id:
            p = lapin_repo.get_lapin_by_id(db, current.pere_id, elevage_id)
            if p:
                frontier.append(p)


def _validate_rabbit_rules(
    db: Session,
    elevage_id: uuid.UUID,
    *,
    lapin_id: uuid.UUID | None,
    sexe: SexeLapin,
    statut: StatutLapin,
    date_naissance: date | None,
    mere_id: uuid.UUID | None,
    pere_id: uuid.UUID | None,
) -> None:
    mere = _load_parent(db, mere_id, elevage_id, "Mère")
    pere = _load_parent(db, pere_id, elevage_id, "Père")

    try:
        valider_coherence_statut(sexe, statut)
        valider_filiation(
            lapin_id=lapin_id,
            date_naissance=date_naissance,
            mere_id=mere.id if mere else None,
            mere_sexe=SexeLapin(mere.sexe) if mere else None,
            mere_naissance=mere.date_naissance if mere else None,
            pere_id=pere.id if pere else None,
            pere_sexe=SexeLapin(pere.sexe) if pere else None,
            pere_naissance=pere.date_naissance if pere else None,
        )
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from None

    if lapin_id is not None:
        _ensure_no_cycle(db, elevage_id, lapin_id, mere)
        _ensure_no_cycle(db, elevage_id, lapin_id, pere)


def list_lapins(
    db: Session,
    elevage_id: uuid.UUID,
    *,
    sexe: SexeLapin | None = None,
    statut: StatutLapin | None = None,
    actif: bool | None = None,
    search: str | None = None,
) -> list[Lapin]:
    return lapin_repo.list_lapins(
        db,
        elevage_id,
        sexe=sexe.value if sexe else None,
        statut=statut.value if statut else None,
        actif=actif,
        search=search,
    )


def get_lapin(db: Session, lapin_id: uuid.UUID, elevage_id: uuid.UUID) -> Lapin:
    lapin = lapin_repo.get_lapin_by_id(db, lapin_id, elevage_id)
    if lapin is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Lapin introuvable")
    return lapin


def create_lapin(db: Session, elevage_id: uuid.UUID, payload: LapinCreateIn) -> Lapin:
    code = payload.code.strip()
    if not code:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Le code est requis")
    if lapin_repo.get_lapin_by_code(db, code, elevage_id):
        raise HTTPException(status.HTTP_409_CONFLICT, "Un lapin avec ce code existe déjà")

    statut = payload.statut or statut_par_defaut(payload.sexe)
    _validate_rabbit_rules(
        db,
        elevage_id,
        lapin_id=None,
        sexe=payload.sexe,
        statut=statut,
        date_naissance=payload.date_naissance,
        mere_id=payload.mere_id,
        pere_id=payload.pere_id,
    )

    lapin = Lapin(
        elevage_id=elevage_id,
        code=code,
        nom=_clean_optional_text(payload.nom),
        sexe=payload.sexe.value,
        race=_clean_optional_text(payload.race),
        couleur=_clean_optional_text(payload.couleur),
        date_naissance=payload.date_naissance,
        mere_id=payload.mere_id,
        pere_id=payload.pere_id,
        statut=statut.value,
    )
    lapin_repo.create_lapin(db, lapin)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Un lapin avec ce code existe déjà") from None
    db.refresh(lapin)
    return lapin


def update_lapin(
    db: Session, lapin_id: uuid.UUID, elevage_id: uuid.UUID, payload: LapinUpdateIn
) -> Lapin:
    lapin = get_lapin(db, lapin_id, elevage_id)
    fields = payload.model_fields_set

    new_code = payload.code.strip() if "code" in fields and payload.code is not None else lapin.code
    if not new_code:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Le code ne peut pas être vide")
    if new_code != lapin.code and lapin_repo.get_lapin_by_code(db, new_code, elevage_id):
        raise HTTPException(status.HTTP_409_CONFLICT, "Un lapin avec ce code existe déjà")

    new_sexe = (
        payload.sexe if "sexe" in fields and payload.sexe is not None else SexeLapin(lapin.sexe)
    )
    new_statut = (
        payload.statut
        if "statut" in fields and payload.statut is not None
        else StatutLapin(lapin.statut)
    )
    new_naissance = payload.date_naissance if "date_naissance" in fields else lapin.date_naissance
    new_mere_id = payload.mere_id if "mere_id" in fields else lapin.mere_id
    new_pere_id = payload.pere_id if "pere_id" in fields else lapin.pere_id

    _validate_rabbit_rules(
        db,
        elevage_id,
        lapin_id=lapin.id,
        sexe=new_sexe,
        statut=new_statut,
        date_naissance=new_naissance,
        mere_id=new_mere_id,
        pere_id=new_pere_id,
    )

    lapin.code = new_code
    if "nom" in fields:
        lapin.nom = _clean_optional_text(payload.nom)
    lapin.sexe = new_sexe.value
    if "race" in fields:
        lapin.race = _clean_optional_text(payload.race)
    if "couleur" in fields:
        lapin.couleur = _clean_optional_text(payload.couleur)
    lapin.date_naissance = new_naissance
    lapin.mere_id = new_mere_id
    lapin.pere_id = new_pere_id
    lapin.statut = new_statut.value
    if "actif" in fields and payload.actif is not None:
        lapin.actif = payload.actif

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Un lapin avec ce code existe déjà") from None
    db.refresh(lapin)
    return lapin


def delete_lapin(
    db: Session, lapin_id: uuid.UUID, elevage_id: uuid.UUID, settings: Settings
) -> None:
    lapin = get_lapin(db, lapin_id, elevage_id)
    photo_filename = lapin.photo_path
    lapin_repo.delete_lapin(db, lapin)
    db.commit()
    photo_service.delete_photo_file(elevage_id, photo_filename, settings)


async def upload_photo(
    db: Session,
    lapin_id: uuid.UUID,
    elevage_id: uuid.UUID,
    file: UploadFile,
    settings: Settings,
) -> Lapin:
    lapin = get_lapin(db, lapin_id, elevage_id)
    new_filename = await photo_service.save_sanitized_photo(file, elevage_id, settings)
    old_filename = lapin.photo_path
    lapin.photo_path = new_filename
    db.commit()
    db.refresh(lapin)
    if old_filename and old_filename != new_filename:
        photo_service.delete_photo_file(elevage_id, old_filename, settings)
    return lapin


def get_photo_file_path(
    db: Session, lapin_id: uuid.UUID, elevage_id: uuid.UUID, settings: Settings
) -> Path:
    lapin = get_lapin(db, lapin_id, elevage_id)
    if not lapin.photo_path:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ce lapin n'a pas de photo")
    path = photo_service.resolve_photo_path(elevage_id, lapin.photo_path, settings)
    if not path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Photo introuvable")
    return path


def delete_photo(
    db: Session, lapin_id: uuid.UUID, elevage_id: uuid.UUID, settings: Settings
) -> Lapin:
    lapin = get_lapin(db, lapin_id, elevage_id)
    old_filename = lapin.photo_path
    lapin.photo_path = None
    db.commit()
    db.refresh(lapin)
    photo_service.delete_photo_file(elevage_id, old_filename, settings)
    return lapin


def _build_ancestor_tree(
    db: Session, elevage_id: uuid.UUID, lapin: Lapin, depth: int, seen: set[uuid.UUID]
) -> LapinAncetreNode:
    node = LapinAncetreNode(lapin=LapinResume.model_validate(lapin))
    if depth <= 0 or lapin.id in seen:
        return node
    next_seen = seen | {lapin.id}
    if lapin.mere_id:
        mere = lapin_repo.get_lapin_by_id(db, lapin.mere_id, elevage_id)
        if mere:
            node.mere = _build_ancestor_tree(db, elevage_id, mere, depth - 1, next_seen)
    if lapin.pere_id:
        pere = lapin_repo.get_lapin_by_id(db, lapin.pere_id, elevage_id)
        if pere:
            node.pere = _build_ancestor_tree(db, elevage_id, pere, depth - 1, next_seen)
    return node


def get_genealogie(
    db: Session, lapin_id: uuid.UUID, elevage_id: uuid.UUID, depth: int = 3
) -> LapinGenealogieOut:
    lapin = get_lapin(db, lapin_id, elevage_id)
    clamped_depth = max(1, min(depth, 5))
    arbre = _build_ancestor_tree(db, elevage_id, lapin, clamped_depth, set())
    descendants = [
        LapinResume.model_validate(child)
        for child in lapin_repo.list_descendants(db, lapin.id, elevage_id)
    ]
    return LapinGenealogieOut(arbre=arbre, descendants=descendants)
