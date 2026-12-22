from io import BytesIO
from pathlib import Path

from PIL import Image

from app.core.config import Settings, get_settings
from app.main import app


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


def _make_jpeg_with_exif() -> bytes:
    img = Image.new("RGB", (60, 40), color=(200, 100, 50))
    exif = Image.Exif()
    exif[0x010F] = "SecretCameraBrand"
    buf = BytesIO()
    img.save(buf, format="JPEG", exif=exif)
    return buf.getvalue()


def test_crud_lapin_et_unicite_code_par_elevage(client):
    session_a = _register_and_login(client, "a@clapier.fr", "Clapier A")
    headers_a = {"Authorization": f"Bearer {session_a['access_token']}"}

    r1 = client.post(
        "/api/lapins",
        headers=headers_a,
        json={
            "code": "A1",
            "nom": "Blanche",
            "sexe": "femelle",
            "race": "Papillon",
            "couleur": "Blanche",
            "date_naissance": "2026-01-15",
        },
    )
    assert r1.status_code == 201
    lapin = r1.json()
    assert lapin["statut"] == "vide"
    assert lapin["has_photo"] is False

    # Doublon de code dans le même élevage -> 409
    r_dup = client.post(
        "/api/lapins",
        headers=headers_a,
        json={"code": "A1", "sexe": "femelle"},
    )
    assert r_dup.status_code == 409

    # Même code autorisé dans un autre élevage
    session_b = _register_and_login(client, "b@clapier.fr", "Clapier B")
    headers_b = {"Authorization": f"Bearer {session_b['access_token']}"}
    assert (
        client.post(
            "/api/lapins",
            headers=headers_b,
            json={"code": "A1", "sexe": "male"},
        ).status_code
        == 201
    )

    # Recherche et modification
    liste = client.get("/api/lapins?q=Blanche", headers=headers_a).json()
    assert len(liste) == 1
    r_patch = client.patch(
        f"/api/lapins/{lapin['id']}",
        headers=headers_a,
        json={"couleur": "Papillon noir", "statut": "gestante"},
    )
    assert r_patch.status_code == 200
    assert r_patch.json()["couleur"] == "Papillon noir"
    assert r_patch.json()["statut"] == "gestante"

    # Suppression
    assert client.delete(f"/api/lapins/{lapin['id']}", headers=headers_a).status_code == 204
    assert client.get(f"/api/lapins/{lapin['id']}", headers=headers_a).status_code == 404


def test_permissions_employe_sur_lapins(client):
    admin = _register_and_login(client, "patron@lapins.fr", "Élevage Droits")
    headers_admin = {"Authorization": f"Bearer {admin['access_token']}"}

    client.post(
        "/api/lapins",
        headers=headers_admin,
        json={"code": "M1", "sexe": "male"},
    )

    # Employé en lecture seule sur lapins
    client.post(
        "/api/users",
        headers=headers_admin,
        json={
            "email": "lecteur@lapins.fr",
            "password": "mot-de-passe-solide",
            "role": "lecteur",
            "permissions": {"lapins": "lecture"},
        },
    )
    lecteur_token = client.post(
        "/api/auth/login",
        json={"email": "lecteur@lapins.fr", "password": "mot-de-passe-solide"},
    ).json()["access_token"]
    h_lecteur = {"Authorization": f"Bearer {lecteur_token}"}

    assert client.get("/api/lapins", headers=h_lecteur).status_code == 200
    assert (
        client.post(
            "/api/lapins", headers=h_lecteur, json={"code": "F1", "sexe": "femelle"}
        ).status_code
        == 403
    )

    # Employé sans droit sur lapins
    client.post(
        "/api/users",
        headers=headers_admin,
        json={
            "email": "compta@lapins.fr",
            "password": "mot-de-passe-solide",
            "role": "eleveur",
            "permissions": {"depenses": "ecriture"},
        },
    )
    compta_token = client.post(
        "/api/auth/login",
        json={"email": "compta@lapins.fr", "password": "mot-de-passe-solide"},
    ).json()["access_token"]
    assert (
        client.get("/api/lapins", headers={"Authorization": f"Bearer {compta_token}"}).status_code
        == 403
    )


def test_anti_idor_lapins_et_parents(client):
    session_a = _register_and_login(client, "idor-a@lapins.fr", "Élevage A")
    session_b = _register_and_login(client, "idor-b@lapins.fr", "Élevage B")
    h_a = {"Authorization": f"Bearer {session_a['access_token']}"}
    h_b = {"Authorization": f"Bearer {session_b['access_token']}"}

    lapin_a = client.post(
        "/api/lapins",
        headers=h_a,
        json={"code": "F-A1", "sexe": "femelle"},
    ).json()

    assert client.get(f"/api/lapins/{lapin_a['id']}", headers=h_b).status_code == 404
    assert (
        client.patch(
            f"/api/lapins/{lapin_a['id']}", headers=h_b, json={"nom": "Pirate"}
        ).status_code
        == 404
    )
    assert client.delete(f"/api/lapins/{lapin_a['id']}", headers=h_b).status_code == 404
    assert client.get(f"/api/lapins/{lapin_a['id']}/genealogie", headers=h_b).status_code == 404

    # Impossible de rattacher une mère d'un autre élevage
    r_cross = client.post(
        "/api/lapins",
        headers=h_b,
        json={"code": "F-B1", "sexe": "femelle", "mere_id": lapin_a["id"]},
    )
    assert r_cross.status_code == 422


def test_genealogie_multi_generations_et_anti_cycle(client):
    session = _register_and_login(client, "gen@lapins.fr", "Généalogie")
    headers = {"Authorization": f"Bearer {session['access_token']}"}

    gm = client.post(
        "/api/lapins",
        headers=headers,
        json={"code": "GM1", "sexe": "femelle", "date_naissance": "2025-01-01"},
    ).json()
    mere = client.post(
        "/api/lapins",
        headers=headers,
        json={
            "code": "M1",
            "sexe": "femelle",
            "date_naissance": "2025-08-01",
            "mere_id": gm["id"],
        },
    ).json()
    pere = client.post(
        "/api/lapins",
        headers=headers,
        json={"code": "P1", "sexe": "male", "date_naissance": "2025-07-01"},
    ).json()
    enfant = client.post(
        "/api/lapins",
        headers=headers,
        json={
            "code": "E1",
            "sexe": "femelle",
            "date_naissance": "2026-03-01",
            "mere_id": mere["id"],
            "pere_id": pere["id"],
        },
    ).json()

    r_gen = client.get(f"/api/lapins/{enfant['id']}/genealogie", headers=headers)
    assert r_gen.status_code == 200
    body = r_gen.json()
    assert body["arbre"]["lapin"]["code"] == "E1"
    assert body["arbre"]["mere"]["lapin"]["code"] == "M1"
    assert body["arbre"]["mere"]["mere"]["lapin"]["code"] == "GM1"
    assert body["arbre"]["pere"]["lapin"]["code"] == "P1"

    r_gen_mere = client.get(f"/api/lapins/{mere['id']}/genealogie", headers=headers)
    assert [d["code"] for d in r_gen_mere.json()["descendants"]] == ["E1"]

    # Cycle interdit : la grand-mère ne peut pas avoir l'enfant comme mère
    assert (
        client.patch(
            f"/api/lapins/{gm['id']}",
            headers=headers,
            json={"mere_id": enfant["id"]},
        ).status_code
        == 422
    )


def test_upload_photo_securise_sans_exif_et_rejets(client, tmp_path: Path):
    app.dependency_overrides[get_settings] = lambda: Settings(
        upload_dir=str(tmp_path),
        max_upload_bytes=50_000,
    )
    session = _register_and_login(client, "photo@lapins.fr", "Élevage Photo")
    headers = {"Authorization": f"Bearer {session['access_token']}"}
    lapin = client.post(
        "/api/lapins", headers=headers, json={"code": "PH1", "sexe": "femelle"}
    ).json()

    # 1. Faux fichier image -> 415
    r_fake = client.post(
        f"/api/lapins/{lapin['id']}/photo",
        headers=headers,
        files={"file": ("evil.jpg", b"not-a-real-image", "image/jpeg")},
    )
    assert r_fake.status_code == 415

    # 2. Fichier trop volumineux -> 413
    r_big = client.post(
        f"/api/lapins/{lapin['id']}/photo",
        headers=headers,
        files={"file": ("big.jpg", b"x" * 50_001, "image/jpeg")},
    )
    assert r_big.status_code == 413

    # 3. JPEG valide avec EXIF -> ré-encodé en WebP sans EXIF et nom aléatoire
    jpeg_bytes = _make_jpeg_with_exif()
    r_ok = client.post(
        f"/api/lapins/{lapin['id']}/photo",
        headers=headers,
        files={"file": ("../../chemin_malicieux.jpg", jpeg_bytes, "image/jpeg")},
    )
    assert r_ok.status_code == 200
    photo_name = r_ok.json()["photo_path"]
    assert photo_name.endswith(".webp")
    assert "chemin_malicieux" not in photo_name
    assert r_ok.json()["has_photo"] is True

    saved_file = tmp_path / session["user"]["elevage_id"] / photo_name
    assert saved_file.is_file()
    with Image.open(saved_file) as cleaned:
        assert cleaned.format == "WEBP"
        assert len(cleaned.getexif()) == 0
    assert b"SecretCameraBrand" not in saved_file.read_bytes()

    # Lecture authentifiée
    r_get = client.get(f"/api/lapins/{lapin['id']}/photo", headers=headers)
    assert r_get.status_code == 200
    assert r_get.headers["content-type"].startswith("image/webp")

    # Non authentifié -> 401
    assert client.get(f"/api/lapins/{lapin['id']}/photo").status_code == 401

    # Suppression de la photo supprime le fichier du disque
    assert client.delete(f"/api/lapins/{lapin['id']}/photo", headers=headers).status_code == 200
    assert not saved_file.exists()
