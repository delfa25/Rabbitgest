"""Parseurs et normalisation pour l'import de fichiers Excel (.xlsx)."""
import re
import unicodedata
from datetime import date, datetime

from app.domain.dashboard import TypeDepense
from app.domain.lapin import SexeLapin, StatutLapin

_MIN_VALID_DATE = date(1950, 1, 1)


def normalize_header(raw: object) -> str:
    """Normalise un en-tête Excel (minuscules, sans accents ni ponctuation)."""
    if raw is None:
        return ""
    text = unicodedata.normalize("NFKD", str(raw))
    ascii_text = "".join(ch for ch in text if not unicodedata.combining(ch))
    cleaned = re.sub(r"[^a-z0-9]+", " ", ascii_text.lower()).strip()
    return cleaned


def clean_code(raw: object) -> str | None:
    if raw is None:
        return None
    val = str(raw).strip()
    return val or None


def parse_excel_date(raw: object) -> date | None:
    """Convertit une cellule date Excel en date Python ; rejette les dates 1900."""
    if raw is None:
        return None
    if isinstance(raw, datetime):
        parsed = raw.date()
        return parsed if parsed >= _MIN_VALID_DATE else None
    if isinstance(raw, date):
        return raw if raw >= _MIN_VALID_DATE else None

    text = str(raw).strip()
    if not text:
        return None

    # ISO YYYY-MM-DD
    m_iso = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", text)
    if m_iso:
        try:
            parsed = date(int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3)))
            return parsed if parsed >= _MIN_VALID_DATE else None
        except ValueError:
            return None

    # JJ/MM/AAAA (ou MM/JJ/AAAA si le 2e champ dépasse 12)
    m_slash = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", text)
    if m_slash:
        a, b, year = int(m_slash.group(1)), int(m_slash.group(2)), int(m_slash.group(3))
        day, month = (b, a) if b > 12 >= a else (a, b)
        try:
            parsed = date(year, month, day)
            return parsed if parsed >= _MIN_VALID_DATE else None
        except ValueError:
            return None
    return None


def parse_int_or_zero(raw: object) -> int:
    if raw is None or raw == "":
        return 0
    if isinstance(raw, bool):
        return int(raw)
    if isinstance(raw, (int, float)):
        return max(0, int(round(raw)))
    text = re.sub(r"[^\d-]", "", str(raw).strip())
    if not text:
        return 0
    try:
        return max(0, int(text))
    except ValueError:
        return 0


def parse_montant(raw: object) -> float | None:
    """Extrait un montant numérique (gère 'CFA4,500', espaces, virgules)."""
    if raw is None or raw == "":
        return None
    if isinstance(raw, (int, float)):
        return float(raw)

    text = str(raw).strip()
    if not text:
        return None
    cleaned = re.sub(r"[^\d,.\-]", "", text)
    if not cleaned:
        return None

    # Si virgule suivie de 3 chiffres (séparateur de milliers style CFA4,500) -> retirer la virgule
    if "," in cleaned and "." not in cleaned:
        parts = cleaned.split(",")
        if len(parts) == 2 and len(parts[1]) == 3:
            cleaned = "".join(parts)
        else:
            cleaned = cleaned.replace(",", ".")
    elif "," in cleaned and "." in cleaned:
        cleaned = cleaned.replace(",", "")

    try:
        return float(cleaned)
    except ValueError:
        return None


def parse_bool_fr(raw: object) -> bool | None:
    if raw is None or raw == "":
        return None
    if isinstance(raw, bool):
        return raw
    norm = normalize_header(raw)
    if norm in {"oui", "yes", "true", "1", "positif", "positive", "ok"} or str(raw).strip() == "+":
        return True
    if norm in {"non", "no", "false", "0", "negatif", "negative"} or str(raw).strip() == "-":
        return False
    return None


def map_type_depense(raw: object) -> TypeDepense:
    norm = normalize_header(raw)
    if any(k in norm for k in ("aliment", "nourriture", "foin", "granule")):
        return TypeDepense.ALIMENTATION
    if any(k in norm for k in ("soin", "vet", "vaccin", "medic", "sante")):
        return TypeDepense.SOINS
    if any(k in norm for k in ("materiel", "cage", "clapi", "equip", "abreuvoir")):
        return TypeDepense.MATERIEL
    return TypeDepense.AUTRE


def parse_sexe(raw: object, default: SexeLapin = SexeLapin.FEMELLE) -> SexeLapin:
    norm = normalize_header(raw)
    if norm in {"m", "male"}:
        return SexeLapin.MALE
    if norm in {"f", "femelle"}:
        return SexeLapin.FEMELLE
    if norm in {"inconnu", "a sexer", "indetermine", "indeterminee", "non sexe"}:
        return SexeLapin.INCONNU
    return default


def parse_statut(raw: object, sexe: SexeLapin) -> StatutLapin:
    norm = normalize_header(raw)
    for statut in StatutLapin:
        if norm == statut.value:
            if sexe == SexeLapin.MALE and statut in {StatutLapin.GESTANTE, StatutLapin.ALLAITANTE}:
                return StatutLapin.REPRODUCTEUR
            if sexe == SexeLapin.INCONNU and statut in {
                StatutLapin.GESTANTE,
                StatutLapin.ALLAITANTE,
                StatutLapin.REPRODUCTEUR,
            }:
                return StatutLapin.ENGRAISSEMENT
            return statut
    if sexe == SexeLapin.INCONNU:
        return StatutLapin.ENGRAISSEMENT
    return StatutLapin.REPRODUCTEUR if sexe == SexeLapin.MALE else StatutLapin.VIDE
