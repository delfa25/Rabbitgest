def _register_and_login(client, email: str, nom_elevage: str):
    client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": "mot-de-passe-solide",
            "nom_elevage": nom_elevage,
        },
    )
    r = client.post(
        "/api/auth/login",
        json={"email": email, "password": "mot-de-passe-solide"},
    )
    return r.json()


def test_admin_cree_et_modifie_employe_avec_droits_modules(client):
    session = _register_and_login(client, "patron@elevage-a.fr", "Élevage A")
    headers = {"Authorization": f"Bearer {session['access_token']}"}

    r_create = client.post(
        "/api/users",
        headers=headers,
        json={
            "email": "Soigneur@Elevage-A.fr",
            "password": "mot-de-passe-solide",
            "role": "eleveur",
            "permissions": {
                "lapins": "ecriture",
                "reproduction": "lecture",
            },
        },
    )
    assert r_create.status_code == 201
    emp = r_create.json()
    assert emp["email"] == "soigneur@elevage-a.fr"
    assert emp["elevage_id"] == session["user"]["elevage_id"]
    assert emp["permissions"]["lapins"] == "ecriture"
    assert emp["permissions"]["reproduction"] == "lecture"
    assert emp["permissions"]["depenses"] == "aucun"

    # L'employé se connecte et retrouve ses droits
    emp_login = client.post(
        "/api/auth/login",
        json={"email": "soigneur@elevage-a.fr", "password": "mot-de-passe-solide"},
    )
    assert emp_login.status_code == 200
    assert emp_login.json()["user"]["permissions"]["lapins"] == "ecriture"

    # L'employé ne peut pas gérer les autres employés (403)
    emp_headers = {"Authorization": f"Bearer {emp_login.json()['access_token']}"}
    assert client.get("/api/users", headers=emp_headers).status_code == 403

    # L'admin ajuste ses droits et le désactive
    r_patch = client.patch(
        f"/api/users/{emp['id']}",
        headers=headers,
        json={
            "actif": False,
            "permissions": {"lapins": "lecture", "depenses": "lecture"},
        },
    )
    assert r_patch.status_code == 200
    assert r_patch.json()["actif"] is False
    assert r_patch.json()["permissions"]["lapins"] == "lecture"
    assert r_patch.json()["permissions"]["depenses"] == "lecture"

    # Un compte désactivé ne peut plus se connecter
    r_disabled = client.post(
        "/api/auth/login",
        json={"email": "soigneur@elevage-a.fr", "password": "mot-de-passe-solide"},
    )
    assert r_disabled.status_code == 403


def test_anti_idor_entre_elevages(client):
    admin_a = _register_and_login(client, "admin-a@exemple.fr", "Élevage A")
    admin_b = _register_and_login(client, "admin-b@exemple.fr", "Élevage B")

    headers_a = {"Authorization": f"Bearer {admin_a['access_token']}"}
    headers_b = {"Authorization": f"Bearer {admin_b['access_token']}"}

    emp_a = client.post(
        "/api/users",
        headers=headers_a,
        json={
            "email": "emp-a@exemple.fr",
            "password": "mot-de-passe-solide",
            "role": "lecteur",
            "permissions": {"lapins": "lecture"},
        },
    ).json()

    # Admin B ne voit jamais les utilisateurs de l'élevage A
    liste_b = client.get("/api/users", headers=headers_b).json()
    assert all(u["elevage_id"] == admin_b["user"]["elevage_id"] for u in liste_b)

    # Admin B ne peut pas modifier un employé de l'élevage A
    r_idor = client.patch(
        f"/api/users/{emp_a['id']}",
        headers=headers_b,
        json={"actif": False},
    )
    assert r_idor.status_code == 404


def test_validations_droits_incoherents(client):
    admin = _register_and_login(client, "admin-val@exemple.fr", "Élevage Val")
    headers = {"Authorization": f"Bearer {admin['access_token']}"}

    # Un lecteur ne peut pas avoir de droits d'écriture
    r_lecteur = client.post(
        "/api/users",
        headers=headers,
        json={
            "email": "lecteur@exemple.fr",
            "password": "mot-de-passe-solide",
            "role": "lecteur",
            "permissions": {"lapins": "ecriture"},
        },
    )
    assert r_lecteur.status_code == 422

    # Le module employes est réservé à l'admin
    r_emp_mod = client.post(
        "/api/users",
        headers=headers,
        json={
            "email": "rh@exemple.fr",
            "password": "mot-de-passe-solide",
            "role": "eleveur",
            "permissions": {"employes": "ecriture"},
        },
    )
    assert r_emp_mod.status_code == 422
