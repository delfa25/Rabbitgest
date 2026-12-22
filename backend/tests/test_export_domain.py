from datetime import date

from app.domain.export_excel import controler_coherence_export, sanitize_excel_cell


def test_sanitize_excel_cell_bloque_injection_formule():
    assert sanitize_excel_cell("=CMD|' /C calc'!A0") == "'=CMD|' /C calc'!A0"
    assert sanitize_excel_cell("+SUM(A1:A2)") == "'+SUM(A1:A2)"
    assert sanitize_excel_cell("-100") == "'-100"
    assert sanitize_excel_cell("@evil") == "'@evil"
    assert sanitize_excel_cell("  Blanche  ") == "Blanche"
    assert sanitize_excel_cell(None) == ""


def test_coherence_detecte_couleurs_dates_et_montants():
    anomalies = controler_coherence_export(
        lapins=[
            {"id": "L1", "code": "A1", "couleur": "Blanche", "date_naissance": date(2026, 1, 1)},
            {"id": "L2", "code": "A2", "couleur": None, "date_naissance": date(1900, 1, 1)},
        ],
        saillies=[
            {
                "id": "S1",
                "femelle_id": "L1",
                "couleur_saillie": "Papillon noir",
                "date_saillie": date(2026, 10, 18),
                "mise_bas_estimee": date(2026, 11, 17),
            }
        ],
        mises_bas=[
            {
                "id": "MB1",
                "saillie_id": "S1",
                "date": date(2026, 10, 30),
            }
        ],
        depenses=[
            {"libelle": "Granulés", "montant": -15.0, "date": date(1900, 1, 1)},
        ],
    )
    messages = [a.message for a in anomalies]
    assert any("Couleur manquante" in m for m in messages)
    assert any("Date de naissance aberrante" in m for m in messages)
    assert any("Couleur divergente" in m for m in messages)
    assert any("Mise bas réelle à 12 j" in m for m in messages)
    assert any("Montant négatif" in m for m in messages)
    assert any("Date de dépense aberrante" in m for m in messages)
