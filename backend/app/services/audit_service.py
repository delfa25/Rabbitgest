import uuid

from fastapi import Request
from sqlalchemy.orm import Session

from app.models import AuditLog, Utilisateur
from app.repositories import audit_repo
from app.schemas.audit import AuditLogOut


def extract_client_ip(request: Request | None) -> str | None:
    if request is None:
        return None
    return request.client.host if request.client else None


def log_event(
    db: Session,
    *,
    action: str,
    elevage_id: uuid.UUID | None = None,
    user: Utilisateur | None = None,
    actor_email: str | None = None,
    cible_type: str | None = None,
    cible_id: object | None = None,
    details: str | None = None,
    ip_address: str | None = None,
    commit: bool = False,
) -> None:
    entry = AuditLog(
        elevage_id=elevage_id if elevage_id is not None else (user.elevage_id if user else None),
        utilisateur_id=user.id if user else None,
        actor_email=actor_email or (user.email if user else None),
        action=action,
        cible_type=cible_type,
        cible_id=str(cible_id) if cible_id is not None else None,
        details=details,
        ip_address=ip_address,
    )
    audit_repo.create_audit_log(db, entry)
    if commit:
        db.commit()


def list_audit_logs(
    db: Session, elevage_id: uuid.UUID, *, action: str | None = None, limit: int = 100
) -> list[AuditLogOut]:
    rows = audit_repo.list_audit_logs_in_elevage(
        db, elevage_id, action=action, limit=max(1, min(limit, 500))
    )
    return [AuditLogOut.model_validate(r) for r in rows]
