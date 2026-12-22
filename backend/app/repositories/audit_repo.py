import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditLog


def create_audit_log(db: Session, entry: AuditLog) -> AuditLog:
    db.add(entry)
    db.flush()
    return entry


def list_audit_logs_in_elevage(
    db: Session,
    elevage_id: uuid.UUID,
    *,
    action: str | None = None,
    limit: int = 100,
) -> list[AuditLog]:
    stmt = select(AuditLog).where(AuditLog.elevage_id == elevage_id)
    if action:
        stmt = stmt.where(AuditLog.action == action)
    stmt = stmt.order_by(AuditLog.created_at.desc()).limit(limit)
    return list(db.scalars(stmt))
