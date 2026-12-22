import pyotp
import pytest
from pydantic import ValidationError
from sqlalchemy import select

from app.core.config import Settings
from app.models import Utilisateur


def _register_and_login(client, email: str, nom_elevage: str) -> dict:
    client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": "mot-de-passe-solide",
            "nom_elevage": nom_elevage,
        },
    )
    return client.post(
        "/api/auth/login",
        json={"email": email, "password": "mot-de-passe-solide"},
    ).json()


def test_secret_court_refuse_hors_dev():
    with pytest.raises(ValidationError):
        Settings(env="homelab", secret_key="trop-court-123456")  # noqa: S106


def test_cycle_2fa_totp_complet_et_chiffrement_secret(client, db_session):
    session = _register_and_login(client, "totp@clapier.fr", "Clapier 2FA")
    headers = {"Authorization": f"Bearer {session['access_token']}"}

    # 1. Setup 2FA -> génère secret + QR code PNG base64, stocké chiffré en base
    r_setup = client.post("/api/auth/2fa/setup", headers=headers)
    assert r_setup.status_code == 200
    setup = r_setup.json()
    assert setup["qr_data_url"].startswith("data:image/png;base64,")
    assert "otpauth://totp/" in setup["otpauth_uri"]

    user_row = db_session.scalar(select(Utilisateur))
    assert user_row.totp_secret_encrypted is not None
    assert setup["secret"] not in user_row.totp_secret_encrypted  # chiffré au repos

    # 2. Activation avec mauvais code -> 400
    assert (
        client.post("/api/auth/2fa/enable", headers=headers, json={"code": "000000"}).status_code
        == 400
    )

    # 3. Activation avec code valide -> 200
    totp = pyotp.TOTP(setup["secret"])
    r_enable = client.post("/api/auth/2fa/enable", headers=headers, json={"code": totp.now()})
    assert r_enable.status_code == 200
    assert r_enable.json()["totp_enabled"] is True

    # 4. Login sans code 2FA -> 401 + en-tête X-2FA-Required
    r_no_code = client.post(
        "/api/auth/login",
        json={"email": "totp@clapier.fr", "password": "mot-de-passe-solide"},
    )
    assert r_no_code.status_code == 401
    assert r_no_code.headers.get("x-2fa-required") == "true"

    # 5. Login avec mauvais code -> 401
    r_bad_code = client.post(
        "/api/auth/login",
        json={
            "email": "totp@clapier.fr",
            "password": "mot-de-passe-solide",
            "totp_code": "000000",
        },
    )
    assert r_bad_code.status_code == 401

    # 6. Login avec code TOTP valide -> 200
    r_ok = client.post(
        "/api/auth/login",
        json={
            "email": "totp@clapier.fr",
            "password": "mot-de-passe-solide",
            "totp_code": totp.now(),
        },
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["user"]["totp_enabled"] is True

    # 7. Désactivation avec mot de passe + code TOTP
    r_dis = client.post(
        "/api/auth/2fa/disable",
        headers=headers,
        json={"password": "mot-de-passe-solide", "code": totp.now()},
    )
    assert r_dis.status_code == 200
    assert r_dis.json()["totp_enabled"] is False


def test_journal_audit_enregistre_actions_et_anti_idor(client):
    adm_a = _register_and_login(client, "aud-a@clapier.fr", "Élevage Audit A")
    adm_b = _register_and_login(client, "aud-b@clapier.fr", "Élevage Audit B")
    h_a = {"Authorization": f"Bearer {adm_a['access_token']}"}
    h_b = {"Authorization": f"Bearer {adm_b['access_token']}"}

    # Créer un employé chez A + tentative de connexion échouée
    r_emp = client.post(
        "/api/users",
        headers=h_a,
        json={
            "email": "emp-audit@clapier.fr",
            "password": "mot-de-passe-solide",
            "role": "lecteur",
            "permissions": {"lapins": "lecture"},
        },
    )
    assert r_emp.status_code == 201
    client.post(
        "/api/auth/login",
        json={"email": "emp-audit@clapier.fr", "password": "mauvais-mot-de-passe"},
    )
    emp_token = client.post(
        "/api/auth/login",
        json={"email": "emp-audit@clapier.fr", "password": "mot-de-passe-solide"},
    ).json()["access_token"]

    # L'employé n'a pas accès au journal d'audit (403)
    assert (
        client.get("/api/audit", headers={"Authorization": f"Bearer {emp_token}"}).status_code
        == 403
    )

    # L'admin A voit ses événements
    logs_a = client.get("/api/audit", headers=h_a).json()
    actions_a = {entry["action"] for entry in logs_a}
    assert {"auth.register", "auth.login", "user.create", "auth.login_failed"} <= actions_a

    # Anti-IDOR : B ne voit aucun log de A
    logs_b = client.get("/api/audit", headers=h_b).json()
    assert all(entry["elevage_id"] == adm_b["user"]["elevage_id"] for entry in logs_b)
    assert all(entry["actor_email"] != "emp-audit@clapier.fr" for entry in logs_b)


def test_en_tetes_securite_et_no_store(client):
    r = client.get("/api/health")
    assert r.headers.get("permissions-policy") == "camera=(), microphone=(), geolocation=()"
    assert r.headers.get("x-frame-options") == "DENY"
    assert r.headers.get("x-content-type-options") == "nosniff"

    r_login = client.post(
        "/api/auth/login",
        json={"email": "nobody@clapier.fr", "password": "wrong"},
    )
    assert r_login.headers.get("cache-control") == "no-store"
