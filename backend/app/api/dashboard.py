from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import Utilisateur
from app.schemas.dashboard import DashboardOut
from app.services import dashboard_service

router = APIRouter(tags=["dashboard"])


@router.get("", response_model=DashboardOut)
def get_dashboard(
    current_user: Utilisateur = Depends(get_current_user),
    date_reference: date | None = None,
    db: Session = Depends(get_db),
) -> DashboardOut:
    return dashboard_service.get_dashboard(
        db, current_user, today=date_reference or date.today()
    )
