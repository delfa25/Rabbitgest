from app.core.security import hash_password, needs_rehash, verify_password


def test_hash_est_argon2id_et_sale():
    h1, h2 = hash_password("un-mot-de-passe-long"), hash_password("un-mot-de-passe-long")
    assert h1.startswith("$argon2id$")
    assert h1 != h2  # sel aléatoire


def test_verification():
    h = hash_password("un-mot-de-passe-long")
    assert verify_password("un-mot-de-passe-long", h)
    assert not verify_password("mauvais-mot-de-passe", h)
    assert not verify_password("x", "pas-un-hash")
    assert not needs_rehash(h)
