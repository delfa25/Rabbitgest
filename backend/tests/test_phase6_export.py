from io import BytesIO

from openpyxl import load_workbook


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


def test_export_excel_complet_coherence_couleurs_dates_et_securite(client):
    session = _register_and_login(client, "exp@clapier.fr", "Clapier Export")
    headers = {"Authorization": f"Bearer {session['access_token']}"}

    # Femelle A1 avec couleur définie -> doit être identique dans Saillis et Mises bas
    f = client.post(
        "/api/lapins",
        headers=headers,
        json={"code": "A1", "nom": "=EVIL()", "sexe": "femelle", "couleur": "Papillon noir"},
    ).json()
    m = client.post(
        "/api/lapins",
        headers=headers,
        json={"code": "M1", "sexe": "male", "couleur": "Blanc"},
    ).json()

    s = client.post(
        "/api/reproduction/saillies",
        headers=headers,
        json={"femelle_id": f["id"], "male_id": m["id"], "date_saillie": "2026-10-18"},
    ).json()
    client.post(
        f"/api/reproduction/saillies/{s['id']}/palpation",
        headers=headers,
        json={"date": "2026-10-30", "positive": True},
    )
    mb = client.post(
        f"/api/reproduction/saillies/{s['id']}/mise-bas",
        headers=headers,
        json={"date": "2026-11-17", "nes": 9, "morts": 1, "males": 4, "femelles": 4},
    ).json()
    client.post(
        f"/api/engraissement/portees/{mb['portee']['id']}/sevrage",
        headers=headers,
        json={"date": "2026-12-22", "morts_maternite": 0},
    )
    client.post(
        "/api/ventes",
        headers=headers,
        json={"portee_id": mb["portee"]["id"], "date": "2027-01-26", "quantite": 4, "prix": 60.0},
    )
    client.post(
        "/api/depenses",
        headers=headers,
        json={
            "libelle": "Granulés",
            "type": "alimentation",
            "montant": 25.0,
            "date": "2026-11-01",
        },
    )

    # Rapport de cohérence : aucune erreur sur ces données propres
    rep = client.get("/api/export/coherence", headers=headers)
    assert rep.status_code == 200
    assert rep.json()["erreurs"] == 0

    # Téléchargement XLSX
    r_xlsx = client.get("/api/export/excel", headers=headers)
    assert r_xlsx.status_code == 200
    assert (
        r_xlsx.headers["content-type"]
        == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    assert "Suivie_lapin.xlsx" in r_xlsx.headers["content-disposition"]

    wb = load_workbook(BytesIO(r_xlsx.content))
    assert set(wb.sheetnames) == {
        "Paramètres & KPI",
        "Lapins",
        "Saillis",
        "Mises bas",
        "Engraissement",
        "Dépenses",
        "Ventes",
    }

    # Neutralisation injection de formule (=EVIL() -> '=EVIL())
    ws_lap = wb["Lapins"]
    assert ws_lap["B2"].value == "'=EVIL()"

    # Feuille Engraissement : liste des petits individuels (8 vivants générés à la mise bas)
    ws_eng = wb["Engraissement"]
    eng_codes = [row[0] for row in ws_eng.iter_rows(min_row=2, values_only=True)]
    assert len(eng_codes) == 8
    assert all(code.startswith("A1-261117-") for code in eng_codes)

    # Couleur identique entre Saillis et Mises bas
    assert wb["Saillis"]["B2"].value == "Papillon noir"
    assert wb["Mises bas"]["B2"].value == "Papillon noir"

    # Formule protégée IFERROR dans Mises bas et Dépenses
    assert str(wb["Mises bas"]["I2"].value).startswith("=IFERROR(")
    assert str(wb["Dépenses"]["D3"].value).startswith("=IFERROR(")


def test_export_isolation_elevage_et_permissions(client):
    session_a = _register_and_login(client, "ea@clapier.fr", "Élevage A")
    session_b = _register_and_login(client, "eb@clapier.fr", "Élevage B")
    h_a = {"Authorization": f"Bearer {session_a['access_token']}"}
    h_b = {"Authorization": f"Bearer {session_b['access_token']}"}

    client.post("/api/lapins", headers=h_a, json={"code": "SECRET-A", "sexe": "femelle"})
    client.post("/api/lapins", headers=h_b, json={"code": "LAPIN-B", "sexe": "male"})

    # B ne reçoit jamais les lapins de A
    wb_b = load_workbook(BytesIO(client.get("/api/export/excel", headers=h_b).content))
    codes_b = [row[0] for row in wb_b["Lapins"].iter_rows(min_row=2, values_only=True)]
    assert codes_b == ["LAPIN-B"]

    # Employé sans accès aux dépenses n'a pas la feuille Dépenses dans son export
    client.post(
        "/api/users",
        headers=h_a,
        json={
            "email": "emp-lapins@clapier.fr",
            "password": "mot-de-passe-solide",
            "role": "lecteur",
            "permissions": {"lapins": "lecture"},
        },
    )
    emp_token = client.post(
        "/api/auth/login",
        json={"email": "emp-lapins@clapier.fr", "password": "mot-de-passe-solide"},
    ).json()["access_token"]
    wb_emp = load_workbook(
        BytesIO(
            client.get(
                "/api/export/excel", headers={"Authorization": f"Bearer {emp_token}"}
            ).content
        )
    )
    assert "Lapins" in wb_emp.sheetnames
    assert "Dépenses" not in wb_emp.sheetnames
    assert "Ventes" not in wb_emp.sheetnames

    # Employé sans aucun droit module -> 403
    client.post(
        "/api/users",
        headers=h_a,
        json={
            "email": "emp-rien@clapier.fr",
            "password": "mot-de-passe-solide",
            "role": "lecteur",
            "permissions": {},
        },
    )
    rien_token = client.post(
        "/api/auth/login",
        json={"email": "emp-rien@clapier.fr", "password": "mot-de-passe-solide"},
    ).json()["access_token"]
    assert (
        client.get(
            "/api/export/excel", headers={"Authorization": f"Bearer {rien_token}"}
        ).status_code
        == 403
    )
