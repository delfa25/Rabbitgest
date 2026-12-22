import uuid
from dataclasses import asdict

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.domain.rules import ElevageRules, build_rules_from_overrides
from app.repositories import parametre_repo
from app.schemas.parametres import ParametresOut, ParametresUpdateIn


def _parse_stored_value(raw: str) -> int | float:
    return float(raw) if "." in raw else int(raw)


def get_rules_for_elevage(db: Session, elevage_id: uuid.UUID) -> ElevageRules:
    rows = parametre_repo.list_parametres(db, elevage_id)
    if not rows:
        return build_rules_from_overrides({})
    return build_rules_from_overrides({r.cle: r.valeur for r in rows})


def get_parametres(db: Session, elevage_id: uuid.UUID) -> ParametresOut:
    rows = parametre_repo.list_parametres(db, elevage_id)
    surcharges = {r.cle: _parse_stored_value(r.valeur) for r in rows}
    rules = build_rules_from_overrides({r.cle: r.valeur for r in rows})
    return ParametresOut(regles=asdict(rules), surcharges=surcharges)


def update_parametres(
    db: Session, elevage_id: uuid.UUID, payload: ParametresUpdateIn
) -> ParametresOut:
    existing = {r.cle: r.valeur for r in parametre_repo.list_parametres(db, elevage_id)}
    merged: dict[str, str | int | float] = {**existing, **payload.parametres}
    try:
        rules = build_rules_from_overrides(merged)
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from None

    to_store = {cle: str(val) for cle, val in payload.parametres.items()}
    parametre_repo.upsert_parametres(db, elevage_id, to_store)
    db.commit()

    rows = parametre_repo.list_parametres(db, elevage_id)
    surcharges = {r.cle: _parse_stored_value(r.valeur) for r in rows}
    return ParametresOut(regles=asdict(rules), surcharges=surcharges)


def reset_parametres(db: Session, elevage_id: uuid.UUID) -> ParametresOut:
    parametre_repo.reset_parametres(db, elevage_id)
    db.commit()
    return ParametresOut(regles=asdict(build_rules_from_overrides({})), surcharges={})
