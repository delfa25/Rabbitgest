from sqlalchemy import select

from app.models import Elevage, Utilisateur

VALID = {
    "email": "Eric@Example.com",
    "password": "mot-de-passe-solide",
    "nom_elevage": "Ma Clapier",
}


def test_inscription_cree_elevage_et_admin(client, db_session):
    r = client.post("/api/auth/register", json=VALID)
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "eric@example.com"  # normalisé en minuscules
    assert body["role"] == "admin"
    assert "password" not in body and "mot_de_passe_hash" not in body

    user = db_session.scalar(select(Utilisateur))
    assert user.mot_de_passe_hash.startswith("$argon2id$")
    assert user.mot_de_passe_hash != VALID["password"]
    assert db_session.scalar(select(Elevage)).nom == "Ma Clapier"
    assert user.elevage_id == db_session.scalar(select(Elevage)).id


def test_email_deja_pris_insensible_a_la_casse(client):
    client.post("/api/auth/register", json=VALID)
    r = client.post("/api/auth/register", json={**VALID, "email": "ERIC@example.com"})
    assert r.status_code == 409


def test_mot_de_passe_trop_court(client):
    r = client.post("/api/auth/register", json={**VALID, "password": "court"})
    assert r.status_code == 422


def test_mot_de_passe_trop_long(client):
    r = client.post("/api/auth/register", json={**VALID, "password": "a" * 129})
    assert r.status_code == 422


def test_email_invalide(client):
    assert client.post("/api/auth/register", json={**VALID, "email": "nope"}).status_code == 422


def test_inscriptions_fermees(client, registration_closed):
    assert client.post("/api/auth/register", json=VALID).status_code == 403
