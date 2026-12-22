"""Contrôles de cohérence et assainissement pour l'export Suivie_lapin.xlsx."""
from dataclasses import dataclass
from datetime import date

from app.domain.rules import DEFAULT_RULES, ElevageRules

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


@dataclass(frozen=True)
class AnomalieCoherence:
    feuille: str
    reference: str
    severite: str  # "erreur" | "avertissement"
    message: str


def sanitize_excel_cell(value: str | None) -> str:
    """Neutralise l'injection de formules Excel (CSV/XLSX formula injection)."""
    if not value:
        return ""
    cleaned = value.strip()
    if cleaned.startswith(_FORMULA_PREFIXES):
        return f"'{cleaned}"
    return cleaned


def controler_coherence_export(
    *,
    lapins: list[dict],
    saillies: list[dict],
    mises_bas: list[dict],
    depenses: list[dict],
    rules: ElevageRules = DEFAULT_RULES,
) -> list[AnomalieCoherence]:
    """Vérifie la cohérence des couleurs, dates et montants avant génération Excel."""
    anomalies: list[AnomalieCoherence] = []
    lapins_by_id = {lap["id"]: lap for lap in lapins}
    saillies_by_id = {s["id"]: s for s in saillies}

    for lap in lapins:
        statut = lap.get("statut", "")
        is_repro = statut not in {"engraissement", "vendu", "decede"}
        if is_repro and not lap.get("couleur"):
            anomalies.append(
                AnomalieCoherence(
                    feuille="Lapins",
                    reference=str(lap.get("code", "?")),
                    severite="avertissement",
                    message="Couleur manquante (risque d'incohérence entre Saillis et Mises bas)",
                )
            )
        if lap.get("date_naissance") and lap["date_naissance"] < date(1950, 1, 1):
            anomalies.append(
                AnomalieCoherence(
                    feuille="Lapins",
                    reference=str(lap.get("code", "?")),
                    severite="erreur",
                    message=f"Date de naissance aberrante ({lap['date_naissance']})",
                )
            )

    for s in saillies:
        femelle = lapins_by_id.get(s.get("femelle_id"))
        code = femelle.get("code", "?") if femelle else "?"
        if s.get("couleur_saillie") and femelle and femelle.get("couleur"):
            if s["couleur_saillie"].strip().lower() != femelle["couleur"].strip().lower():
                anomalies.append(
                    AnomalieCoherence(
                        feuille="Saillis",
                        reference=str(code),
                        severite="erreur",
                        message=(
                            f"Couleur divergente pour {code} : "
                            f"{s['couleur_saillie']} vs {femelle['couleur']}"
                        ),
                    )
                )
        if s.get("date_saillie") and s.get("mise_bas_estimee"):
            duree = (s["mise_bas_estimee"] - s["date_saillie"]).days
            if duree < rules.gestation_min_jours or duree > rules.gestation_max_jours:
                anomalies.append(
                    AnomalieCoherence(
                        feuille="Saillis",
                        reference=str(code),
                        severite="avertissement",
                        message=(
                            f"Durée de gestation estimée ({duree} j) hors plage "
                            f"{rules.gestation_min_jours}-{rules.gestation_max_jours} j"
                        ),
                    )
                )

    for mb in mises_bas:
        s = saillies_by_id.get(mb.get("saillie_id"))
        femelle = lapins_by_id.get(s.get("femelle_id")) if s else None
        code = femelle.get("code", "?") if femelle else "?"
        if s and mb.get("date"):
            duree_reelle = (mb["date"] - s["date_saillie"]).days
            if duree_reelle < rules.gestation_min_jours or duree_reelle > rules.gestation_max_jours:
                anomalies.append(
                    AnomalieCoherence(
                        feuille="Mises bas",
                        reference=str(code),
                        severite="avertissement",
                        message=(
                            f"Mise bas réelle à {duree_reelle} j de la saillie "
                            f"(attendu {rules.gestation_min_jours}-{rules.gestation_max_jours} j)"
                        ),
                    )
                )
            if s.get("mise_bas_estimee") and mb["date"] != s["mise_bas_estimee"]:
                ecart = abs((mb["date"] - s["mise_bas_estimee"]).days)
                if ecart > 4:
                    anomalies.append(
                        AnomalieCoherence(
                            feuille="Mises bas",
                            reference=str(code),
                            severite="avertissement",
                            message=(
                                f"Écart de {ecart} j entre mise bas estimée "
                                f"({s['mise_bas_estimee']}) et réelle ({mb['date']})"
                            ),
                        )
                    )

    for dep in depenses:
        if dep.get("montant", 0) < 0:
            anomalies.append(
                AnomalieCoherence(
                    feuille="Dépenses",
                    reference=str(dep.get("libelle", "?")),
                    severite="erreur",
                    message="Montant négatif détecté",
                )
            )
        if dep.get("date") and dep["date"] < date(1950, 1, 1):
            anomalies.append(
                AnomalieCoherence(
                    feuille="Dépenses",
                    reference=str(dep.get("libelle", "?")),
                    severite="erreur",
                    message=f"Date de dépense aberrante ({dep['date']})",
                )
            )

    return anomalies
