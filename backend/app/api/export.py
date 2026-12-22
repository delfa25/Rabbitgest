from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import Utilisateur
from app.schemas.export import CoherenceReportOut
from app.services import audit_service, export_service

router = APIRouter(tags=["export"])

_XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@router.get("/coherence", response_model=CoherenceReportOut)
def get_coherence(
    current_user: Utilisateur = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CoherenceReportOut:
    return export_service.get_coherence_report(db, current_user)


@router.get("/excel")
def download_excel(
    request: Request,
    current_user: Utilisateur = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    content = export_service.export_excel_for_user(db, current_user)
    audit_service.log_event(
        db,
        action="export.excel",
        user=current_user,
        cible_type="excel",
        ip_address=audit_service.extract_client_ip(request),
        commit=True,
    )
    return Response(
        content=content,
        media_type=_XLSX_MEDIA_TYPE,
        headers={"Content-Disposition": 'attachment; filename="Suivie_lapin.xlsx"'},
    )
