import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.domain.engraissement import effectif_disponible_vente, valider_vente
from app.models import Vente
from app.repositories import engraissement_repo, lapin_repo, reproduction_repo
from app.schemas.ventes import VenteCreateIn, VenteOut, VenteUpdateIn
from app.services import parametre_service


def list_ventes(db: Session, elevage_id: uuid.UUID) -> list[VenteOut]:
    ventes = engraissement_repo.list_ventes(db, elevage_id)
    portees = {p.id: p for p in engraissement_repo.list_portees(db, elevage_id)}
    mises_bas = {m.id: m for m in reproduction_repo.list_mises_bas_in_elevage(db, elevage_id)}
    saillies = {s.id: s for s in reproduction_repo.list_saillies(db, elevage_id)}
    codes = {lapin.id: lapin.code for lapin in lapin_repo.list_lapins(db, elevage_id)}

    result: list[VenteOut] = []
    for vente in ventes:
        portee = portees.get(vente.portee_id)
        mb = mises_bas.get(portee.mise_bas_id) if portee else None
        saillie = saillies.get(mb.saillie_id) if mb else None
        femelle_code = codes.get(saillie.femelle_id, "?") if saillie else "?"
        result.append(
            VenteOut(
                id=vente.id,
                elevage_id=vente.elevage_id,
                portee_id=vente.portee_id,
                femelle_code=femelle_code,
                date=vente.date,
                quantite=vente.quantite,
                prix=float(vente.prix),
                created_at=vente.created_at,
            )
        )
    return result


def create_vente(
    db: Session, elevage_id: uuid.UUID, payload: VenteCreateIn
) -> VenteOut:
    rules = parametre_service.get_rules_for_elevage(db, elevage_id)
    portee = engraissement_repo.get_portee_by_id(db, payload.portee_id, elevage_id)
    if portee is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Portée introuvable")
    mb = engraissement_repo.get_mise_bas_by_id(db, portee.mise_bas_id, elevage_id)
    if mb is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Mise bas associée introuvable")
    saillie = engraissement_repo.get_saillie_by_id(db, mb.saillie_id, elevage_id)
    femelle = (
        lapin_repo.get_lapin_by_id(db, saillie.femelle_id, elevage_id) if saillie else None
    )

    deja_vendus = sum(
        v.quantite for v in engraissement_repo.list_ventes_for_portee(db, portee.id, elevage_id)
    )
    disponibles = effectif_disponible_vente(
        vivants_naissance=max(0, mb.nes - mb.morts),
        morts_maternite=portee.morts_maternite,
        morts_engraissement=portee.morts_engraissement,
        deja_vendus=deja_vendus,
    )

    try:
        valider_vente(
            date_mise_bas=mb.date,
            date_vente_effective=payload.date,
            quantite=payload.quantite,
            disponibles=disponibles,
            prix=float(payload.prix),
            rules=rules,
        )
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from None

    vente = Vente(
        elevage_id=elevage_id,
        portee_id=portee.id,
        date=payload.date,
        quantite=payload.quantite,
        prix=payload.prix,
    )
    engraissement_repo.create_vente(db, vente)
    db.commit()
    db.refresh(vente)
    return VenteOut(
        id=vente.id,
        elevage_id=vente.elevage_id,
        portee_id=vente.portee_id,
        femelle_code=femelle.code if femelle else "?",
        date=vente.date,
        quantite=vente.quantite,
        prix=float(vente.prix),
        created_at=vente.created_at,
    )


def update_vente(
    db: Session, vente_id: uuid.UUID, elevage_id: uuid.UUID, payload: VenteUpdateIn
) -> VenteOut:
    vente = engraissement_repo.get_vente_by_id(db, vente_id, elevage_id)
    if vente is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Vente introuvable")

    rules = parametre_service.get_rules_for_elevage(db, elevage_id)
    portee = engraissement_repo.get_portee_by_id(db, vente.portee_id, elevage_id)
    mb = (
        engraissement_repo.get_mise_bas_by_id(db, portee.mise_bas_id, elevage_id)
        if portee
        else None
    )
    if portee is None or mb is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Portée associée introuvable")

    fields = payload.model_fields_set
    new_date = payload.date if "date" in fields and payload.date else vente.date
    new_qty = payload.quantite if "quantite" in fields and payload.quantite else vente.quantite
    new_prix = payload.prix if "prix" in fields and payload.prix is not None else vente.prix

    autres_vendus = sum(
        v.quantite
        for v in engraissement_repo.list_ventes_for_portee(db, portee.id, elevage_id)
        if v.id != vente.id
    )
    disponibles = effectif_disponible_vente(
        vivants_naissance=max(0, mb.nes - mb.morts),
        morts_maternite=portee.morts_maternite,
        morts_engraissement=portee.morts_engraissement,
        deja_vendus=autres_vendus,
    )
    try:
        valider_vente(
            date_mise_bas=mb.date,
            date_vente_effective=new_date,
            quantite=new_qty,
            disponibles=disponibles,
            prix=float(new_prix),
            rules=rules,
        )
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from None

    vente.date = new_date
    vente.quantite = new_qty
    vente.prix = new_prix
    db.commit()
    db.refresh(vente)

    saillie = engraissement_repo.get_saillie_by_id(db, mb.saillie_id, elevage_id)
    femelle = (
        lapin_repo.get_lapin_by_id(db, saillie.femelle_id, elevage_id) if saillie else None
    )
    return VenteOut(
        id=vente.id,
        elevage_id=vente.elevage_id,
        portee_id=vente.portee_id,
        femelle_code=femelle.code if femelle else "?",
        date=vente.date,
        quantite=vente.quantite,
        prix=float(vente.prix),
        created_at=vente.created_at,
    )


def delete_vente(db: Session, vente_id: uuid.UUID, elevage_id: uuid.UUID) -> None:
    vente = engraissement_repo.get_vente_by_id(db, vente_id, elevage_id)
    if vente is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Vente introuvable")
    engraissement_repo.delete_vente(db, vente)
    db.commit()
