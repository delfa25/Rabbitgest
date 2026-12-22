from typing import Annotated

from fastapi import APIRouter, Depends, File, Request, Response, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.models import Utilisateur
from app.schemas.import_excel import ImportReportOut
from app.services import audit_service, import_service

router = APIRouter(tags=["import"])

_XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@router.get("/template")
def download_template(
    _: Utilisateur = Depends(require_admin),
) -> Response:
    content = import_service.build_import_template_bytes()
    return Response(
        content=content,
        media_type=_XLSX_MEDIA_TYPE,
        headers={"Content-Disposition": 'attachment; filename="modele_import_cuniculture.xlsx"'},
    )


@router.post("/excel", response_model=ImportReportOut)
async def import_excel(
    file: Annotated[UploadFile, File()],
    request: Request,
    admin: Utilisateur = Depends(require_admin),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ImportReportOut:
    report = await import_service.import_excel_for_admin(db, admin.elevage_id, file, settings)
    audit_service.log_event(
        db,
        action="import.excel",
        user=admin,
        cible_type="excel",
        details=(
            f"lapins={report.lapins_crees}, saillies={report.saillies_crees}, "
            f"mises_bas={report.mises_bas_crees}, depenses={report.depenses_crees}"
        ),
        ip_address=audit_service.extract_client_ip(request),
        commit=True,
    )
    return report
