from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, health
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
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
        return response

    app.include_router(health.router, prefix="/api")
    app.include_router(auth.router, prefix="/api/auth")
    return app


app = create_app()
