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


def _creer_couple(client, headers):
    f = client.post(
        "/api/lapins", headers=headers, json={"code": "A1", "sexe": "femelle"}
    ).json()
    m = client.post(
        "/api/lapins", headers=headers, json={"code": "M1", "sexe": "male"}
    ).json()
    return f, m


def test_cycle_reproduction_complet_et_statuts_automatiques(client):
    session = _register_and_login(client, "repro@clapier.fr", "Clapier Repro")
    headers = {"Authorization": f"Bearer {session['access_token']}"}
    femelle, male = _creer_couple(client, headers)

    # 1. Saillie du 18/10/2026 -> mise bas estimée le 17/11/2026
    r_saillie = client.post(
        "/api/reproduction/saillies",
        headers=headers,
        json={
            "femelle_id": femelle["id"],
            "male_id": male["id"],
            "date_saillie": "2026-10-18",
        },
    )
    assert r_saillie.status_code == 201
    saillie = r_saillie.json()
    assert saillie["mise_bas_estimee"] == "2026-11-17"

    # 2. Palpation positive -> statut femelle passe à 'gestante'
    r_palp = client.post(
        f"/api/reproduction/saillies/{saillie['id']}/palpation",
        headers=headers,
        json={"date": "2026-10-30", "positive": True},
    )
    assert r_palp.status_code == 201
    femelle_maj = client.get(f"/api/lapins/{femelle['id']}", headers=headers).json()
    assert femelle_maj["statut"] == "gestante"

    # Une femelle déjà gestante ne peut pas recevoir une seconde saillie
    assert (
        client.post(
            "/api/reproduction/saillies",
            headers=headers,
            json={
                "femelle_id": femelle["id"],
                "male_id": male["id"],
                "date_saillie": "2026-11-01",
            },
        ).status_code
        == 422
    )

    # 3. Mise bas le 17/11/2026 -> portée calculée + femelle passe à 'allaitante'
    r_mb = client.post(
        f"/api/reproduction/saillies/{saillie['id']}/mise-bas",
        headers=headers,
        json={"date": "2026-11-17", "nes": 9, "morts": 1, "males": 4, "femelles": 4},
    )
    assert r_mb.status_code == 201
    mb = r_mb.json()
    assert mb["vivants"] == 8
    assert mb["portee"]["date_sevrage"] == "2026-12-22"
    assert mb["portee"]["date_vente_prevue"] == "2027-01-26"
    assert mb["portee"]["date_prochaine_saillie"] == "2026-12-29"
    assert (
        client.get(f"/api/lapins/{femelle['id']}", headers=headers).json()["statut"]
        == "allaitante"
    )

    # 4. Vérifier les indicateurs globaux
    resume = client.get("/api/reproduction/resume", headers=headers).json()
    assert resume["total_saillies"] == 1
    assert resume["palpations_positives"] == 1
    assert resume["total_mises_bas"] == 1
    assert resume["taux_fertilite"] == 1.0
    assert resume["taux_fecondite"] == 1.0


def test_palpation_negative_remet_vide_et_bloque_mise_bas(client):
    session = _register_and_login(client, "neg@clapier.fr", "Clapier Neg")
    headers = {"Authorization": f"Bearer {session['access_token']}"}
    femelle, male = _creer_couple(client, headers)

    saillie = client.post(
        "/api/reproduction/saillies",
        headers=headers,
        json={"femelle_id": femelle["id"], "male_id": male["id"], "date_saillie": "2026-10-18"},
    ).json()

    r_palp = client.post(
        f"/api/reproduction/saillies/{saillie['id']}/palpation",
        headers=headers,
        json={"date": "2026-10-30", "positive": False},
    )
    assert r_palp.status_code == 201
    assert client.get(f"/api/lapins/{femelle['id']}", headers=headers).json()["statut"] == "vide"

    # Impossible d'enregistrer une mise bas après une palpation négative
    assert (
        client.post(
            f"/api/reproduction/saillies/{saillie['id']}/mise-bas",
            headers=headers,
            json={"date": "2026-11-17", "nes": 8},
        ).status_code
        == 422
    )


def test_verification_ratio_7_pour_1(client):
    session = _register_and_login(client, "ratio@clapier.fr", "Clapier Ratio")
    headers = {"Authorization": f"Bearer {session['access_token']}"}

    client.post("/api/lapins", headers=headers, json={"code": "M1", "sexe": "male"})
    for i in range(1, 8):
        client.post("/api/lapins", headers=headers, json={"code": f"F{i}", "sexe": "femelle"})

    ok = client.get("/api/reproduction/ratio", headers=headers).json()
    assert ok["ratio_ok"] is True
    assert ok["nb_males"] == 1
    assert ok["nb_femelles"] == 7
    assert ok["alerte"] is None

    # 8e femelle -> alerte ratio dépassé
    client.post("/api/lapins", headers=headers, json={"code": "F8", "sexe": "femelle"})
    ko = client.get("/api/reproduction/ratio", headers=headers).json()
    assert ko["ratio_ok"] is False
    assert ko["nb_femelles"] == 8
    assert ko["alerte"] is not None


def test_anti_idor_et_permissions_reproduction(client):
    session_a = _register_and_login(client, "ra@clapier.fr", "Élevage A")
    session_b = _register_and_login(client, "rb@clapier.fr", "Élevage B")
    h_a = {"Authorization": f"Bearer {session_a['access_token']}"}
    h_b = {"Authorization": f"Bearer {session_b['access_token']}"}

    femelle_a, male_a = _creer_couple(client, h_a)
    saillie_a = client.post(
        "/api/reproduction/saillies",
        headers=h_a,
        json={"femelle_id": femelle_a["id"], "male_id": male_a["id"], "date_saillie": "2026-10-18"},
    ).json()

    # B ne voit ni ne modifie les saillies de A
    assert client.get("/api/reproduction/saillies", headers=h_b).json() == []
    assert (
        client.post(
            f"/api/reproduction/saillies/{saillie_a['id']}/palpation",
            headers=h_b,
            json={"date": "2026-10-30", "positive": True},
        ).status_code
        == 404
    )
    r_del = client.delete(f"/api/reproduction/saillies/{saillie_a['id']}", headers=h_b)
    assert r_del.status_code == 404

    # B ne peut pas saillir un lapin de A
    male_b = client.post("/api/lapins", headers=h_b, json={"code": "M-B", "sexe": "male"}).json()
    assert (
        client.post(
            "/api/reproduction/saillies",
            headers=h_b,
            json={
                "femelle_id": femelle_a["id"],
                "male_id": male_b["id"],
                "date_saillie": "2026-10-18",
            },
        ).status_code
        == 422
    )

    # Employé avec uniquement 'lecture' sur reproduction ne peut pas créer de saillie
    client.post(
        "/api/users",
        headers=h_a,
        json={
            "email": "lec-repro@clapier.fr",
            "password": "mot-de-passe-solide",
            "role": "lecteur",
            "permissions": {"reproduction": "lecture"},
        },
    )
    lec_token = client.post(
        "/api/auth/login",
        json={"email": "lec-repro@clapier.fr", "password": "mot-de-passe-solide"},
    ).json()["access_token"]
    h_lec = {"Authorization": f"Bearer {lec_token}"}
    assert client.get("/api/reproduction/saillies", headers=h_lec).status_code == 200
    assert (
        client.post(
            "/api/reproduction/saillies",
            headers=h_lec,
            json={
                "femelle_id": femelle_a["id"],
                "male_id": male_a["id"],
                "date_saillie": "2026-10-18",
            },
        ).status_code
        == 403
    )
