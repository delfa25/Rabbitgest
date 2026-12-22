from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.session import get_db
from app.models import Utilisateur
from app.schemas.audit import AuditLogOut
from app.services import audit_service

router = APIRouter(tags=["audit"])


@router.get("", response_model=list[AuditLogOut])
def list_audit_logs(
    admin: Utilisateur = Depends(require_admin),
    action: str | None = Query(default=None, max_length=64),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[AuditLogOut]:
    return audit_service.list_audit_logs(
        db, admin.elevage_id, action=action, limit=limit
    )
