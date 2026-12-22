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


def _setup_portee(
    client,
    headers,
    *,
    nes: int = 5,
    morts: int = 1,
    males: int = 2,
    femelles: int = 2,
):
    f = client.post(
        "/api/lapins",
        headers=headers,
        json={"code": "A1", "sexe": "femelle", "race": "Papillon", "couleur": "Blanche"},
    ).json()
    m = client.post(
        "/api/lapins",
        headers=headers,
        json={"code": "M1", "sexe": "male", "race": "Hyla", "couleur": "Blanc"},
    ).json()
    s = client.post(
        "/api/reproduction/saillies",
        headers=headers,
        json={"femelle_id": f["id"], "male_id": m["id"], "date_saillie": "2026-09-30"},
    ).json()
    assert s["date_palpation_estimee"] == "2026-10-12"
    mb = client.post(
        f"/api/reproduction/saillies/{s['id']}/mise-bas",
        headers=headers,
        json={
            "date": "2026-10-30",
            "nes": nes,
            "morts": morts,
            "males": males,
            "femelles": femelles,
        },
    ).json()
    return f, m, mb["portee"]["id"]


def test_creation_auto_lapereaux_a_la_mise_bas_et_evolution(client):
    session = _register_and_login(client, "gen-lap@clapier.fr", "Clapier Auto")
    headers = {"Authorization": f"Bearer {session['access_token']}"}
    # À la naissance on ne saisit que nés=5, morts=1 (sexe encore inconnu) -> 4 créés en 'inconnu'
    mere, pere, portee_id = _setup_portee(client, headers, nes=5, morts=1, males=0, femelles=0)

    portees = client.get("/api/engraissement/portees", headers=headers).json()
    portee = next(p for p in portees if p["id"] == portee_id)
    assert len(portee["lapereaux"]) == 4
    assert portee["femelle_code"] == "A1"
    assert portee["male_code"] == "M1"

    # Les fiches apparaissent dans /api/lapins avec filiation, portee_id, date_naissance et statut
    lapins = client.get("/api/lapins", headers=headers).json()
    lapereaux = [lap for lap in lapins if lap["portee_id"] == portee_id]
    assert len(lapereaux) == 4
    assert all(lap["sexe"] == "inconnu" for lap in lapereaux)
    for lap in lapereaux:
        assert lap["mere_id"] == mere["id"]
        assert lap["pere_id"] == pere["id"]
        assert lap["date_naissance"] == "2026-10-30"
        assert lap["statut"] == "engraissement"

    # En grandissant, on précise le sexe et on passe une femelle en reproductrice ('vide')
    jeune = lapereaux[0]
    assert (
        client.patch(
            f"/api/lapins/{jeune['id']}",
            headers=headers,
            json={"statut": "reproducteur"},
        ).status_code
        == 422
    )
    r_up = client.patch(
        f"/api/lapins/{jeune['id']}",
        headers=headers,
        json={"sexe": "femelle", "nom": "Relève 1", "couleur": "Tachetée", "statut": "vide"},
    )
    assert r_up.status_code == 200
    assert r_up.json()["sexe"] == "femelle"
    assert r_up.json()["statut"] == "vide"

    # Vérification endpoint consanguinité en ligne
    consang = client.get("/api/reproduction/consanguinite", headers=headers).json()
    couples = consang["couples_actuels"]
    assert len(couples) >= 1
    assert any(c["femelle_code"] == "A1" and c["compatible"] is True for c in couples)
    assert any(c["femelle_code"] == jeune["code"] and c["compatible"] is False for c in couples)


def test_generer_lapereaux_complement_anti_idor_et_permissions(client):
    adm_a = _register_and_login(client, "ga@clapier.fr", "Élevage GA")
    adm_b = _register_and_login(client, "gb@clapier.fr", "Élevage GB")
    h_a = {"Authorization": f"Bearer {adm_a['access_token']}"}
    h_b = {"Authorization": f"Bearer {adm_b['access_token']}"}
    _, _, portee_a_id = _setup_portee(client, h_a, nes=4, morts=0, males=2, femelles=2)

    # Les 4 sont déjà générés -> en demander 1 de plus échoue (422)
    r_over = client.post(
        f"/api/engraissement/portees/{portee_a_id}/generer-lapereaux",
        headers=h_a,
        json={"nb_males": 1, "nb_femelles": 0},
    )
    assert r_over.status_code == 422

    # Si on supprime une fiche, on peut la re-générer avec préfixe personnalisé
    lapins_a = client.get("/api/lapins", headers=h_a).json()
    cible = next(lap for lap in lapins_a if lap["portee_id"] == portee_a_id)
    assert client.delete(f"/api/lapins/{cible['id']}", headers=h_a).status_code == 204
    r_regen = client.post(
        f"/api/engraissement/portees/{portee_a_id}/generer-lapereaux",
        headers=h_a,
        json={"nb_males": 1, "nb_femelles": 0, "prefixe_code": "LOT1"},
    )
    assert r_regen.status_code == 200
    assert any(lap["code"].startswith("LOT1-") for lap in r_regen.json()["lapereaux"])

    # Anti-IDOR : élevage B -> 404
    assert (
        client.post(
            f"/api/engraissement/portees/{portee_a_id}/generer-lapereaux",
            headers=h_b,
            json={"nb_males": 1, "nb_femelles": 0},
        ).status_code
        == 404
    )

    # Employé avec écriture sur engraissement mais seulement lecture sur lapins -> 403
    client.post(
        "/api/users",
        headers=h_a,
        json={
            "email": "emp-gen@clapier.fr",
            "password": "mot-de-passe-solide",
            "role": "eleveur",
            "permissions": {"engraissement": "ecriture", "lapins": "lecture"},
        },
    )
    emp_token = client.post(
        "/api/auth/login",
        json={"email": "emp-gen@clapier.fr", "password": "mot-de-passe-solide"},
    ).json()["access_token"]
    assert (
        client.post(
            f"/api/engraissement/portees/{portee_a_id}/generer-lapereaux",
            headers={"Authorization": f"Bearer {emp_token}"},
            json={"nb_males": 1, "nb_femelles": 0},
        ).status_code
        == 403
    )
