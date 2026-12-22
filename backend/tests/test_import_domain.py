from datetime import date, datetime

from app.domain.dashboard import TypeDepense
from app.domain.import_excel import (
    map_type_depense,
    normalize_header,
    parse_bool_fr,
    parse_excel_date,
    parse_montant,
)


def test_parse_excel_date_rejette_1900_et_gere_formats():
    assert parse_excel_date(datetime(1900, 2, 10)) is None
    assert parse_excel_date("03/02/1900") is None
    assert parse_excel_date("18/10/2026") == date(2026, 10, 18)
    assert parse_excel_date("11/17/2026") == date(2026, 11, 17)
    assert parse_excel_date("2026-12-22") == date(2026, 12, 22)


def test_parse_montant_et_type_depense():
    assert parse_montant("CFA4,500") == 4500.0
    assert parse_montant("18,50") == 18.5
    assert parse_montant(-46372) == -46372.0
    assert map_type_depense("Nourriture") == TypeDepense.ALIMENTATION
    assert map_type_depense("Vaccin VHD") == TypeDepense.SOINS
    assert map_type_depense("Cage bois") == TypeDepense.MATERIEL
    assert map_type_depense("Divers") == TypeDepense.AUTRE


def test_normalize_header_et_bool():
    assert normalize_header("Date de mise bas") == "date de mise bas"
    assert normalize_header("Couleure F") == "couleure f"
    assert parse_bool_fr("Oui") is True
    assert parse_bool_fr("Non") is False
