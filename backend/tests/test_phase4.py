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


def _setup_portee(client, headers, date_saillie="2026-09-30", date_mb="2026-10-30"):
    f = client.post("/api/lapins", headers=headers, json={"code": "A1", "sexe": "femelle"}).json()
    m = client.post("/api/lapins", headers=headers, json={"code": "M1", "sexe": "male"}).json()
    s = client.post(
        "/api/reproduction/saillies",
        headers=headers,
        json={"femelle_id": f["id"], "male_id": m["id"], "date_saillie": date_saillie},
    ).json()
    mb = client.post(
        f"/api/reproduction/saillies/{s['id']}/mise-bas",
        headers=headers,
        json={"date": date_mb, "nes": 9, "morts": 0, "males": 4, "femelles": 5},
    ).json()
    return f, m, mb["portee"]["id"]


def test_sevrage_pesees_mortalite_et_rationnement(client):
    session = _register_and_login(client, "eng@clapier.fr", "Clapier Engraissement")
    headers = {"Authorization": f"Bearer {session['access_token']}"}
    femelle, _, portee_id = _setup_portee(client, headers)

    # Avant sevrage, la femelle est allaitante
    femelle_init = client.get(f"/api/lapins/{femelle['id']}", headers=headers).json()
    assert femelle_init["statut"] == "allaitante"

    # Sevrage à J+35 (04/12/2026) avec 1 perte en maternité -> 8 sevrés, alerte >10 %
    r_sev = client.post(
        f"/api/engraissement/portees/{portee_id}/sevrage",
        headers=headers,
        json={"date": "2026-12-04", "morts_maternite": 1},
    )
    assert r_sev.status_code == 200
    detail = r_sev.json()
    assert detail["effectif_sevre"] == 8
    assert detail["disponibles"] == 8
    assert detail["alerte_mortalite"] is True  # 1/9 = 11.11 % > 10 %

    # La femelle repasse automatiquement à 'vide'
    assert client.get(f"/api/lapins/{femelle['id']}", headers=headers).json()["statut"] == "vide"

    # Pesée et mortalité en engraissement
    r_pesee = client.post(
        f"/api/engraissement/portees/{portee_id}/pesees",
        headers=headers,
        json={"date": "2026-12-18", "poids_moyen_g": 1350},
    )
    assert r_pesee.status_code == 201
    r_mort = client.post(
        f"/api/engraissement/portees/{portee_id}/mortalite",
        headers=headers,
        json={"morts_engraissement": 1},
    )
    assert r_mort.status_code == 200
    assert r_mort.json()["disponibles"] == 7
    assert len(r_mort.json()["pesees"]) == 1

    # Rationnement au 04/12/2026 : 1 femelle vide (100g) + 1 mâle (100g)
    # + 7 lapereaux à J+35 (base 400g / 4 lap. -> 700g) = 900 g/j
    ration = client.get(
        "/api/engraissement/rationnement?date_calcul=2026-12-04", headers=headers
    ).json()
    assert ration["total_g_par_jour"] == 900
    assert ration["total_kg_par_jour"] == 0.9


def test_ventes_minimum_10_semaines_et_stock(client):
    session = _register_and_login(client, "vente@clapier.fr", "Clapier Vente")
    headers = {"Authorization": f"Bearer {session['access_token']}"}
    _, _, portee_id = _setup_portee(client, headers)

    client.post(
        f"/api/engraissement/portees/{portee_id}/sevrage",
        headers=headers,
        json={"date": "2026-12-04", "morts_maternite": 0},
    )

    # Trop tôt : 07/01/2027 (< 10 semaines depuis 30/10/2026) -> 422
    r_early = client.post(
        "/api/ventes",
        headers=headers,
        json={"portee_id": portee_id, "date": "2027-01-07", "quantite": 4, "prix": 40},
    )
    assert r_early.status_code == 422

    # Autorisé dès le 08/01/2027
    r_ok = client.post(
        "/api/ventes",
        headers=headers,
        json={"portee_id": portee_id, "date": "2027-01-08", "quantite": 5, "prix": 62.5},
    )
    assert r_ok.status_code == 201
    vente = r_ok.json()
    assert vente["prix"] == 62.5

    # Sur-vente refusée (il reste 4 lapins sur 9)
    r_over = client.post(
        "/api/ventes",
        headers=headers,
        json={"portee_id": portee_id, "date": "2027-01-10", "quantite": 5, "prix": 50},
    )
    assert r_over.status_code == 422

    # Suppression vente restaure le stock
    assert client.delete(f"/api/ventes/{vente['id']}", headers=headers).status_code == 204
    portees = client.get("/api/engraissement/portees", headers=headers).json()
    assert portees[0]["disponibles"] == 9


def test_parametres_10_commandements_par_elevage(client):
    session_a = _register_and_login(client, "pa@clapier.fr", "Élevage A")
    session_b = _register_and_login(client, "pb@clapier.fr", "Élevage B")
    h_a = {"Authorization": f"Bearer {session_a['access_token']}"}
    h_b = {"Authorization": f"Bearer {session_b['access_token']}"}

    r_upd = client.put(
        "/api/parametres",
        headers=h_a,
        json={"parametres": {"sevrage_jours": 40, "vente_min_semaines": 12}},
    )
    assert r_upd.status_code == 200
    assert r_upd.json()["regles"]["sevrage_jours"] == 40
    assert r_upd.json()["surcharges"] == {"sevrage_jours": 40, "vente_min_semaines": 12}

    # Élevage B garde les valeurs par défaut
    assert client.get("/api/parametres", headers=h_b).json()["regles"]["sevrage_jours"] == 35

    # Nouvelle mise bas chez A utilise sevrage à 40 j
    _, _, _ = _setup_portee(client, h_a, date_saillie="2026-10-01", date_mb="2026-11-01")
    portee_a = client.get("/api/engraissement/portees", headers=h_a).json()[0]
    assert portee_a["date_sevrage_prevue"] == "2026-12-11"  # 01/11 + 40 j
    assert portee_a["date_vente_prevue"] == "2027-01-24"  # 01/11 + 12 semaines

    # Réinitialisation
    r_reset = client.delete("/api/parametres", headers=h_a)
    assert r_reset.status_code == 200
    assert r_reset.json()["regles"]["sevrage_jours"] == 35


def test_anti_idor_et_permissions_phase4(client):
    session_a = _register_and_login(client, "p4a@clapier.fr", "Élevage 4A")
    session_b = _register_and_login(client, "p4b@clapier.fr", "Élevage 4B")
    h_a = {"Authorization": f"Bearer {session_a['access_token']}"}
    h_b = {"Authorization": f"Bearer {session_b['access_token']}"}
    _, _, portee_a_id = _setup_portee(client, h_a)

    assert (
        client.post(
            f"/api/engraissement/portees/{portee_a_id}/sevrage",
            headers=h_b,
            json={"date": "2026-12-04", "morts_maternite": 0},
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/ventes",
            headers=h_b,
            json={"portee_id": portee_a_id, "date": "2027-01-10", "quantite": 1, "prix": 15},
        ).status_code
        == 404
    )
