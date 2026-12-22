from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import Depends
from sqlalchemy import select

from app.api.deps import require_module_access
from app.core.config import get_settings
from app.core.security import decode_access_token
from app.main import app
from app.models import ModuleApp, NiveauAcces, RefreshToken, Utilisateur

ADMIN_DATA = {
    "email": "admin@clapier.fr",
    "password": "mot-de-passe-solide",
    "nom_elevage": "Clapier Test",
}


def _register_and_login(client, data=None):
    payload = data or ADMIN_DATA
    client.post("/api/auth/register", json=payload)
    return client.post(
        "/api/auth/login",
        json={"email": payload["email"], "password": payload["password"]},
    )


def test_login_retourne_jwt_et_cookie_httponly(client):
    r = _register_and_login(client)
    assert r.status_code == 200
    body = r.json()
    assert body["token_type"] == "bearer"  # noqa: S105
    assert body["expires_in"] == 900
    assert body["user"]["email"] == "admin@clapier.fr"
    assert body["user"]["elevage_nom"] == "Clapier Test"
    assert body["user"]["permissions"]["lapins"] == "ecriture"

    claims = decode_access_token(body["access_token"], get_settings())
    assert claims["role"] == "admin"
    assert claims["elevage_id"] == body["user"]["elevage_id"]

    set_cookie = r.headers.get("set-cookie", "")
    assert "refresh_token=" in set_cookie
    assert "HttpOnly" in set_cookie


def test_login_refuse_mauvais_mot_de_passe(client):
    client.post("/api/auth/register", json=ADMIN_DATA)
    r = client.post(
        "/api/auth/login",
        json={"email": ADMIN_DATA["email"], "password": "mauvais-mot-de-passe"},
    )
    assert r.status_code == 401


def test_me_protege_par_jwt(client):
    assert client.get("/api/auth/me").status_code == 401

    login_resp = _register_and_login(client)
    token = login_resp.json()["access_token"]
    r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["email"] == "admin@clapier.fr"


def test_refresh_rotation_et_detection_reutilisation(client, db_session):
    _register_and_login(client)
    ancien_cookie = client.cookies.get("refresh_token")
    assert ancien_cookie

    r1 = client.post("/api/auth/refresh")
    assert r1.status_code == 200
    nouveau_cookie = client.cookies.get("refresh_token")
    assert nouveau_cookie and nouveau_cookie != ancien_cookie

    # Simulation d'un vol et réutilisation de l'ancien jeton déjà tourné
    client.cookies.set("refresh_token", ancien_cookie)
    r2 = client.post("/api/auth/refresh")
    assert r2.status_code == 401

    # Tous les jetons actifs de l'utilisateur doivent être révoqués
    actifs = list(db_session.scalars(select(RefreshToken).where(RefreshToken.revoked_at.is_(None))))
    assert actifs == []


def test_refresh_expire_refuse(client, db_session):
    _register_and_login(client)
    token_row = db_session.scalar(select(RefreshToken))
    token_row.expires_at = datetime.now(UTC) - timedelta(minutes=1)
    db_session.commit()

    r = client.post("/api/auth/refresh")
    assert r.status_code == 401


def test_logout_revoque_refresh_token(client):
    _register_and_login(client)
    assert client.post("/api/auth/logout").status_code == 204
    assert client.post("/api/auth/refresh").status_code == 401


def test_rate_limit_sur_login(client):
    client.post("/api/auth/register", json=ADMIN_DATA)
    for _ in range(20):
        resp = client.post(
            "/api/auth/login",
            json={"email": ADMIN_DATA["email"], "password": "mauvais-mot-de-passe"},
        )
        assert resp.status_code == 401

    blocked = client.post(
        "/api/auth/login",
        json={"email": ADMIN_DATA["email"], "password": "mauvais-mot-de-passe"},
    )
    assert blocked.status_code == 429


def test_garde_permission_module(client):
    login_admin = _register_and_login(client)
    admin_token = login_admin.json()["access_token"]

    # Création d'un employé avec lecture seule sur lapins et aucun droit sur ventes
    r_emp = client.post(
        "/api/users",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "email": "employe@clapier.fr",
            "password": "mot-de-passe-solide",
            "role": "eleveur",
            "permissions": {"lapins": "lecture", "ventes": "aucun"},
        },
    )
    assert r_emp.status_code == 201

    login_emp = client.post(
        "/api/auth/login",
        json={"email": "employe@clapier.fr", "password": "mot-de-passe-solide"},
    )
    emp_token = login_emp.json()["access_token"]

    ReadGuard = Annotated[
        Utilisateur, Depends(require_module_access(ModuleApp.LAPINS, NiveauAcces.LECTURE))
    ]
    WriteGuard = Annotated[
        Utilisateur, Depends(require_module_access(ModuleApp.LAPINS, NiveauAcces.ECRITURE))
    ]

    @app.get("/api/_test/lapins-read")
    def _lapins_read(_: ReadGuard):
        return {"ok": True}

    @app.get("/api/_test/lapins-write")
    def _lapins_write(_: WriteGuard):
        return {"ok": True}

    try:
        r_read = client.get(
            "/api/_test/lapins-read", headers={"Authorization": f"Bearer {emp_token}"}
        )
        assert r_read.status_code == 200
        r_write_emp = client.get(
            "/api/_test/lapins-write", headers={"Authorization": f"Bearer {emp_token}"}
        )
        assert r_write_emp.status_code == 403
        r_write_adm = client.get(
            "/api/_test/lapins-write", headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert r_write_adm.status_code == 200
    finally:
        test_paths = {"/api/_test/lapins-read", "/api/_test/lapins-write"}
        app.router.routes = [
            route for route in app.router.routes if getattr(route, "path", "") not in test_paths
        ]
