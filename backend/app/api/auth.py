from fastapi import APIRouter, Cookie, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import Settings, get_settings
from app.core.rate_limit import auth_rate_limiter
from app.db.session import get_db
from app.models import Utilisateur
from app.schemas.auth import (
    LoginIn,
    RegisterIn,
    TokenOut,
    TotpDisableIn,
    TotpSetupOut,
    TotpVerifyIn,
    UserOut,
    UserWithPermissionsOut,
)
from app.services import audit_service, auth_service

router = APIRouter(tags=["auth"])

_REFRESH_COOKIE = "refresh_token"


def _set_refresh_cookie(response: Response, raw_token: str, settings: Settings) -> None:
    response.set_cookie(
        key=_REFRESH_COOKIE,
        value=raw_token,
        max_age=settings.refresh_token_days * 86400,
        httponly=True,
        secure=settings.env != "dev",
        samesite="lax",
        path="/api/auth",
    )


def _clear_refresh_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        key=_REFRESH_COOKIE,
        httponly=True,
        secure=settings.env != "dev",
        samesite="lax",
        path="/api/auth",
    )


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(auth_rate_limiter)],
)
def register(
    payload: RegisterIn,
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Utilisateur:
    ip = audit_service.extract_client_ip(request)
    return auth_service.register_elevage(db, payload, settings, ip_address=ip)


@router.post(
    "/login",
    response_model=TokenOut,
    dependencies=[Depends(auth_rate_limiter)],
)
def login(
    payload: LoginIn,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> TokenOut:
    ip = audit_service.extract_client_ip(request)
    token_out, raw_refresh = auth_service.login_user(db, payload, settings, ip_address=ip)
    _set_refresh_cookie(response, raw_refresh, settings)
    return token_out


@router.post(
    "/refresh",
    response_model=TokenOut,
    dependencies=[Depends(auth_rate_limiter)],
)
def refresh(
    response: Response,
    refresh_token: str | None = Cookie(default=None, alias=_REFRESH_COOKIE),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> TokenOut:
    token_out, new_raw_refresh = auth_service.refresh_session(db, refresh_token, settings)
    _set_refresh_cookie(response, new_raw_refresh, settings)
    return token_out


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    refresh_token: str | None = Cookie(default=None, alias=_REFRESH_COOKIE),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> None:
    auth_service.logout_session(db, refresh_token)
    _clear_refresh_cookie(response, settings)


@router.get("/me", response_model=UserWithPermissionsOut)
def me(
    current_user: Utilisateur = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserWithPermissionsOut:
    return auth_service.get_user_with_permissions(db, current_user)


@router.post("/2fa/setup", response_model=TotpSetupOut)
def setup_2fa(
    current_user: Utilisateur = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> TotpSetupOut:
    return auth_service.setup_totp(db, current_user, settings)


@router.post(
    "/2fa/enable",
    response_model=UserWithPermissionsOut,
    dependencies=[Depends(auth_rate_limiter)],
)
def enable_2fa(
    payload: TotpVerifyIn,
    request: Request,
    current_user: Utilisateur = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> UserWithPermissionsOut:
    ip = audit_service.extract_client_ip(request)
    return auth_service.enable_totp(db, current_user, payload.code, settings, ip_address=ip)


@router.post(
    "/2fa/disable",
    response_model=UserWithPermissionsOut,
    dependencies=[Depends(auth_rate_limiter)],
)
def disable_2fa(
    payload: TotpDisableIn,
    request: Request,
    current_user: Utilisateur = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> UserWithPermissionsOut:
    ip = audit_service.extract_client_ip(request)
    return auth_service.disable_totp(
        db, current_user, payload.password, payload.code, settings, ip_address=ip
    )
