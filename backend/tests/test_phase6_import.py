from datetime import date
from io import BytesIO

from openpyxl import Workbook, load_workbook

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


def _build_suivie_lapin_sample() -> bytes:
    wb = Workbook()
    ws_cmd = wb.active
    ws_cmd.title = "10 commandements"
    ws_cmd.append(["Libelle", "Desscription"])
    ws_cmd.append(["Sexe ratio", "7 femelle pour 1 male"])

    ws_sai = wb.create_sheet("Saillis")
    ws_sai.append(
        [
            "Male",
            "Couleure M",
            "Femelle",
            "Couleure F",
            "Date sailli",
            "Estimation date mise bas",
            "Mise bas effective",
            "Prochain saillie",
        ]
    )
    ws_sai.append(
        [
            "M1",
            "Blanc",
            "A1",
            "Blanche",
            date(2026, 10, 18),
            date(2026, 11, 17),
            date(2026, 11, 17),
            date(2026, 12, 29),
        ]
    )
    ws_sai.append(
        [
            "M1",
            "Blanc",
            "A2",
            "Papillon noir",
            date(2026, 11, 16),
            date(2026, 12, 16),
            None,
            date(1900, 2, 10),
        ]
    )
    ws_sai.append(
        [
            "M1",
            "Blanc",
            "A3",
            "Papillon marron",
            date(2026, 11, 16),
            date(2026, 12, 16),
            None,
            date(1900, 2, 10),
        ]
    )
    ws_sai.append([None, None, None, None, None, 30, None, date(1900, 2, 10)])

    ws_mb = wb.create_sheet("Mises bas")
    ws_mb.append(
        [
            "Femelle",
            "Couleure",
            "Date mise bas",
            "Nbre petits",
            "Nbre petits mort",
            "Restant",
            "Nbre Male",
            "Nbre Femelle",
        ]
    )
    ws_mb.append(["A1", "Papillon noir", date(2026, 10, 30), 5, 4, 1, None, None])
    ws_mb.append(["A2", "Papillon marron", date(2026, 10, 23), 5, 4, 1, None, None])
    ws_mb.append(["A3", "Blanche", date(2026, 11, 17), 6, 2, 4, None, None])
    ws_mb.append([None, None, None, None, None, 0, None, None])

    ws_dep = wb.create_sheet("Dépenses")
    ws_dep.append(["Libelle", "Montant", "Date", "intervalle jours", "Type"])
    ws_dep.append(["Aliment", "CFA4,500", date(2026, 11, 26), 0, "Nourriture"])
    ws_dep.append(["Aliment", 4500, date(2026, 12, 16), 20, "Nourriture"])
    ws_dep.append([None, None, None, -46372, None])

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_import_reserve_admin_et_validation_fichier(client):
    admin = _register_and_login(client, "imp-adm@clapier.fr", "Clapier Import")
    h_adm = {"Authorization": f"Bearer {admin['access_token']}"}

    # Employé avec droits d'écriture sur tous les modules métier -> toujours 403 sur /api/import/*
    client.post(
        "/api/users",
        headers=h_adm,
        json={
            "email": "emp-import@clapier.fr",
            "password": "mot-de-passe-solide",
            "role": "eleveur",
            "permissions": {
                "lapins": "ecriture",
                "reproduction": "ecriture",
                "depenses": "ecriture",
            },
        },
    )
    emp_token = client.post(
        "/api/auth/login",
        json={"email": "emp-import@clapier.fr", "password": "mot-de-passe-solide"},
    ).json()["access_token"]
    h_emp = {"Authorization": f"Bearer {emp_token}"}

    assert client.get("/api/import/template").status_code == 401
    assert client.get("/api/import/template", headers=h_emp).status_code == 403
    assert (
        client.post(
            "/api/import/excel",
            headers=h_emp,
            files={"file": ("test.xlsx", b"fake", "application/octet-stream")},
        ).status_code
        == 403
    )

    # Faux fichier XLSX -> 415
    r_fake = client.post(
        "/api/import/excel",
        headers=h_adm,
        files={"file": ("evil.xlsx", b"not-a-zip", "application/vnd.ms-excel")},
    )
    assert r_fake.status_code == 415

    # Fichier trop volumineux -> 413
    app.dependency_overrides[get_settings] = lambda: Settings(max_upload_bytes=100)
    r_big = client.post(
        "/api/import/excel",
        headers=h_adm,
        files={"file": ("big.xlsx", b"PK\x03\x04" + b"0" * 200, "application/octet-stream")},
    )
    assert r_big.status_code == 413


def test_telechargement_modele_et_reimport_idempotent(client):
    admin = _register_and_login(client, "tpl@clapier.fr", "Clapier Modèle")
    headers = {"Authorization": f"Bearer {admin['access_token']}"}

    r_tpl = client.get("/api/import/template", headers=headers)
    assert r_tpl.status_code == 200
    assert "modele_import_cuniculture.xlsx" in r_tpl.headers["content-disposition"]

    wb = load_workbook(BytesIO(r_tpl.content))
    assert {
        "Mode d'emploi",
        "Lapins",
        "Saillis",
        "Mises bas",
        "Engraissement",
        "Dépenses",
    } <= set(wb.sheetnames)

    # 1er import du modèle
    r_imp1 = client.post(
        "/api/import/excel",
        headers=headers,
        files={
            "file": (
                "modele.xlsx",
                r_tpl.content,
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )
    assert r_imp1.status_code == 200
    rep1 = r_imp1.json()
    assert rep1["lapins_crees"] == 2
    assert rep1["lapereaux_crees"] == 7
    assert rep1["saillies_crees"] == 1
    assert rep1["palpations_crees"] == 1
    assert rep1["mises_bas_crees"] == 1
    assert rep1["depenses_crees"] == 1

    lapins_list = client.get("/api/lapins", headers=headers).json()
    jeune_1 = next(lap for lap in lapins_list if lap["code"] == "A1-261117-M1")
    assert jeune_1["nom"] == "Jeune 1"
    assert jeune_1["statut"] == "engraissement"

    # 2e import du même fichier -> idempotent (aucun doublon créé)
    r_imp2 = client.post(
        "/api/import/excel",
        headers=headers,
        files={"file": ("modele.xlsx", r_tpl.content, "application/octet-stream")},
    )
    assert r_imp2.status_code == 200
    rep2 = r_imp2.json()
    assert rep2["lapins_crees"] == 0
    assert rep2["lapereaux_crees"] == 0
    assert rep2["saillies_crees"] == 0
    assert rep2["mises_bas_crees"] == 0
    assert rep2["depenses_crees"] == 0


def test_import_suivie_lapin_xlsx_et_isolation_elevage(client):
    adm_a = _register_and_login(client, "sa@clapier.fr", "Élevage A")
    adm_b = _register_and_login(client, "sb@clapier.fr", "Élevage B")
    h_a = {"Authorization": f"Bearer {adm_a['access_token']}"}
    h_b = {"Authorization": f"Bearer {adm_b['access_token']}"}

    xlsx_bytes = _build_suivie_lapin_sample()
    r_imp = client.post(
        "/api/import/excel",
        headers=h_a,
        files={"file": ("Suivie_lapin.xlsx", xlsx_bytes, "application/octet-stream")},
    )
    assert r_imp.status_code == 200
    rep = r_imp.json()
    assert rep["lapins_crees"] == 4  # M1, A1, A2, A3
    assert rep["lapereaux_crees"] == 6  # 1 + 1 + 4 générés automatiquement
    assert rep["mises_bas_crees"] == 3
    assert rep["depenses_crees"] == 2
    assert len(rep["avertissements"]) >= 1
    assert any("Couleur divergente" in w["message"] for w in rep["avertissements"])

    # Dépenses bien converties ('Nourriture' -> 'alimentation', 'CFA4,500' -> 4500.0)
    deps = client.get("/api/depenses", headers=h_a).json()
    assert len(deps) == 2
    assert all(d["type"] == "alimentation" and d["montant"] == 4500.0 for d in deps)

    # Élevage B reste complètement isolé
    assert client.get("/api/lapins", headers=h_b).json() == []
    assert client.get("/api/depenses", headers=h_b).json() == []

    # Export puis ré-import chez Élevage B : conserve les lapereaux 'À sexer' sans doublons
    exp_bytes = client.get("/api/export/excel", headers=h_a).content
    r_roundtrip = client.post(
        "/api/import/excel",
        headers=h_b,
        files={"file": ("export.xlsx", exp_bytes, "application/octet-stream")},
    ).json()
    assert r_roundtrip["lapins_crees"] == 10  # 4 adultes + 6 petits depuis Lapins
    assert r_roundtrip["lapereaux_crees"] == 0  # déjà liés, pas de doublons !
    lapins_b = client.get("/api/lapins", headers=h_b).json()
    assert sum(1 for lap in lapins_b if lap["sexe"] == "inconnu") == 6
