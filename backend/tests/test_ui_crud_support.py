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


def test_patch_et_delete_complets_sur_tous_modules(client):
    admin = _register_and_login(client, "crud@clapier.fr", "Clapier CRUD")
    headers = {"Authorization": f"Bearer {admin['access_token']}"}

    # 1. Employé : création puis suppression (admin protégé)
    emp = client.post(
        "/api/users",
        headers=headers,
        json={
            "email": "emp-del@clapier.fr",
            "password": "mot-de-passe-solide",
            "role": "lecteur",
            "permissions": {"lapins": "lecture"},
        },
    ).json()
    assert client.delete(f"/api/users/{admin['user']['id']}", headers=headers).status_code == 400
    assert client.delete(f"/api/users/{emp['id']}", headers=headers).status_code == 204

    # 2. Saillie : PATCH recalcule mise_bas_estimee
    f = client.post("/api/lapins", headers=headers, json={"code": "F1", "sexe": "femelle"}).json()
    m = client.post("/api/lapins", headers=headers, json={"code": "M1", "sexe": "male"}).json()
    saillie = client.post(
        "/api/reproduction/saillies",
        headers=headers,
        json={"femelle_id": f["id"], "male_id": m["id"], "date_saillie": "2026-10-01"},
    ).json()
    s_patch = client.patch(
        f"/api/reproduction/saillies/{saillie['id']}",
        headers=headers,
        json={"date_saillie": "2026-10-18"},
    )
    assert s_patch.status_code == 200
    assert s_patch.json()["mise_bas_estimee"] == "2026-11-17"

    # 3. Portée & pesée : PATCH portée + DELETE pesée
    mb = client.post(
        f"/api/reproduction/saillies/{saillie['id']}/mise-bas",
        headers=headers,
        json={"date": "2026-11-17", "nes": 8, "morts": 0},
    ).json()
    portee_id = mb["portee"]["id"]
    pesee = client.post(
        f"/api/engraissement/portees/{portee_id}/pesees",
        headers=headers,
        json={"date": "2026-12-10", "poids_moyen_g": 950},
    ).json()
    p_patch = client.patch(
        f"/api/engraissement/portees/{portee_id}",
        headers=headers,
        json={"sevrage_effectif_date": "2026-12-22", "morts_maternite": 1},
    )
    assert p_patch.status_code == 200
    assert p_patch.json()["effectif_sevre"] == 7
    r_del_pesee = client.delete(f"/api/engraissement/pesees/{pesee['id']}", headers=headers)
    assert r_del_pesee.status_code == 204

    # 4. Vente : PATCH recalcule et contrôle le stock
    vente = client.post(
        "/api/ventes",
        headers=headers,
        json={"portee_id": portee_id, "date": "2027-01-26", "quantite": 3, "prix": 45.0},
    ).json()
    v_patch = client.patch(
        f"/api/ventes/{vente['id']}",
        headers=headers,
        json={"quantite": 5, "prix": 75.0},
    )
    assert v_patch.status_code == 200
    assert v_patch.json()["quantite"] == 5
    assert v_patch.json()["prix"] == 75.0

    # Suppression portée impossible tant qu'une vente existe
    r_del_portee = client.delete(f"/api/engraissement/portees/{portee_id}", headers=headers)
    assert r_del_portee.status_code == 409
