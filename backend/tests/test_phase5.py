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


def test_crud_depenses_et_intervalles_achats(client):
    session = _register_and_login(client, "dep@clapier.fr", "Clapier Dépenses")
    headers = {"Authorization": f"Bearer {session['access_token']}"}

    r1 = client.post(
        "/api/depenses",
        headers=headers,
        json={
            "libelle": "Granulés 25kg",
            "type": "alimentation",
            "montant": 18.5,
            "date": "2026-10-01",
        },
    )
    assert r1.status_code == 201
    d1 = r1.json()

    r2 = client.post(
        "/api/depenses",
        headers=headers,
        json={
            "libelle": "Granulés 25kg",
            "type": "alimentation",
            "montant": 21.5,
            "date": "2026-10-15",
        },
    )
    assert r2.status_code == 201

    client.post(
        "/api/depenses",
        headers=headers,
        json={
            "libelle": "Vaccin VHD",
            "type": "soins",
            "montant": 30.0,
            "date": "2026-10-20",
        },
    )

    resume = client.get("/api/depenses/resume", headers=headers).json()
    assert resume["total_depenses"] == 70.0
    assert resume["nombre_depenses"] == 3
    assert resume["intervalle_moyen_global_jours"] == 9.5

    alim = next(x for x in resume["par_type"] if x["type"] == "alimentation")
    assert alim["total"] == 40.0
    assert alim["intervalle_moyen_jours"] == 14.0

    r_patch = client.patch(
        f"/api/depenses/{d1['id']}",
        headers=headers,
        json={"montant": 20.0},
    )
    assert r_patch.status_code == 200
    assert r_patch.json()["montant"] == 20.0

    assert client.delete(f"/api/depenses/{d1['id']}", headers=headers).status_code == 204
    assert len(client.get("/api/depenses?type=soins", headers=headers).json()) == 1


def test_dashboard_kpis_rentabilite_et_alertes(client):
    session = _register_and_login(client, "dash@clapier.fr", "Clapier Dashboard")
    headers = {"Authorization": f"Bearer {session['access_token']}"}

    f = client.post("/api/lapins", headers=headers, json={"code": "A1", "sexe": "femelle"}).json()
    m = client.post("/api/lapins", headers=headers, json={"code": "M1", "sexe": "male"}).json()

    # Saillie 1 -> palpation positive -> mise bas le 30/10/2026 (9 nés) -> vente le 08/01/2027
    s1 = client.post(
        "/api/reproduction/saillies",
        headers=headers,
        json={"femelle_id": f["id"], "male_id": m["id"], "date_saillie": "2026-09-30"},
    ).json()
    client.post(
        f"/api/reproduction/saillies/{s1['id']}/palpation",
        headers=headers,
        json={"date": "2026-10-12", "positive": True},
    )
    mb1 = client.post(
        f"/api/reproduction/saillies/{s1['id']}/mise-bas",
        headers=headers,
        json={"date": "2026-10-30", "nes": 9, "morts": 0, "males": 4, "femelles": 5},
    ).json()
    portee1_id = mb1["portee"]["id"]
    client.post(
        f"/api/engraissement/portees/{portee1_id}/sevrage",
        headers=headers,
        json={"date": "2026-12-04", "morts_maternite": 0},
    )
    client.post(
        "/api/ventes",
        headers=headers,
        json={"portee_id": portee1_id, "date": "2027-01-08", "quantite": 5, "prix": 75.0},
    )

    # Dépenses de 100 EUR -> coût par lapin vendu = 100 / 5 = 20.0
    client.post(
        "/api/depenses",
        headers=headers,
        json={
            "libelle": "Foin + granulés",
            "type": "alimentation",
            "montant": 100.0,
            "date": "2026-11-15",
        },
    )

    # Saillie 2 le 18/12/2026 -> aucune palpation encore, test alerte palpation au 28/12/2026 (J+10)
    client.post(
        "/api/reproduction/saillies",
        headers=headers,
        json={"femelle_id": f["id"], "male_id": m["id"], "date_saillie": "2026-12-18"},
    )

    dash = client.get("/api/dashboard?date_reference=2026-12-28", headers=headers).json()
    assert dash["kpis"]["taux_fertilite"] == 0.5  # 1 palpation pos / 2 saillies
    assert dash["kpis"]["taux_fecondite"] == 1.0  # 1 mise bas / 1 palpation pos
    assert dash["kpis"]["taille_portee_moyenne"] == 9.0
    assert dash["kpis"]["cycle_moyen_jours"] == 79.0  # 30/09 -> 18/12

    assert dash["rentabilite"]["total_depenses"] == 100.0
    assert dash["rentabilite"]["total_ventes"] == 75.0
    assert dash["rentabilite"]["lapins_vendus"] == 5
    assert dash["rentabilite"]["cout_par_lapin_vendu"] == 20.0
    assert dash["rentabilite"]["marge_nette"] == -25.0

    # Au 28/12/2026 : alerte palpation de la saillie 2 (prévue 30/12, J-2)
    types_alertes = [a["type_alerte"] for a in dash["alertes"]]
    assert "palpation" in types_alertes


def test_anti_idor_et_masquage_finance_dashboard(client):
    session_a = _register_and_login(client, "da@clapier.fr", "Élevage A")
    session_b = _register_and_login(client, "db@clapier.fr", "Élevage B")
    h_a = {"Authorization": f"Bearer {session_a['access_token']}"}
    h_b = {"Authorization": f"Bearer {session_b['access_token']}"}

    dep_a = client.post(
        "/api/depenses",
        headers=h_a,
        json={"libelle": "Achat A", "type": "materiel", "montant": 50.0, "date": "2026-10-01"},
    ).json()

    assert client.get("/api/depenses", headers=h_b).json() == []
    assert client.delete(f"/api/depenses/{dep_a['id']}", headers=h_b).status_code == 404

    # Employé sans droit sur 'depenses' ne voit pas la rentabilité sur le dashboard
    client.post(
        "/api/users",
        headers=h_a,
        json={
            "email": "soigneur-d@clapier.fr",
            "password": "mot-de-passe-solide",
            "role": "eleveur",
            "permissions": {"lapins": "lecture", "reproduction": "lecture"},
        },
    )
    emp_token = client.post(
        "/api/auth/login",
        json={"email": "soigneur-d@clapier.fr", "password": "mot-de-passe-solide"},
    ).json()["access_token"]
    h_emp = {"Authorization": f"Bearer {emp_token}"}

    assert client.get("/api/depenses", headers=h_emp).status_code == 403
    dash_emp = client.get("/api/dashboard", headers=h_emp).json()
    assert dash_emp["rentabilite"] is None
