from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    audit,
    auth,
    dashboard,
    depenses,
    engraissement,
    export,
    health,
    import_excel,
    lapins,
    parametres,
    reproduction,
    users,
    ventes,
)
from app.core.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    docs = "/api/docs" if settings.env == "dev" else None  # pas de Swagger en prod
    app = FastAPI(title="Cuniculture API", version="0.1.0", docs_url=docs, redoc_url=None,
                  openapi_url="/api/openapi.json" if docs else None)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
        expose_headers=["X-2FA-Required"],
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
        if request.url.path.startswith(("/api/auth", "/api/audit", "/api/export", "/api/import")):
            response.headers["Cache-Control"] = "no-store"
        return response

    app.include_router(health.router, prefix="/api")
    app.include_router(auth.router, prefix="/api/auth")
    app.include_router(users.router, prefix="/api/users")
    app.include_router(lapins.router, prefix="/api/lapins")
    app.include_router(reproduction.router, prefix="/api/reproduction")
    app.include_router(engraissement.router, prefix="/api/engraissement")
    app.include_router(ventes.router, prefix="/api/ventes")
    app.include_router(parametres.router, prefix="/api/parametres")
    app.include_router(depenses.router, prefix="/api/depenses")
    app.include_router(dashboard.router, prefix="/api/dashboard")
    app.include_router(export.router, prefix="/api/export")
    app.include_router(import_excel.router, prefix="/api/import")
    app.include_router(audit.router, prefix="/api/audit")
    return app


app = create_app()
