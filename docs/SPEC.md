# Spécification métier

Source : `Suivie_lapin.xlsx` (feuilles 10 commandements, Saillis, Mises bas, Dépenses).

## Cycle de reproduction (valeurs par défaut)
| Événement | Règle | Exemple du fichier |
|---|---|---|
| Mise bas estimée | saillie + 30 j (28 à 32 admis) | 18/10/2026 → 17/11/2026 |
| Prochaine saillie | mise bas + 42 j | 17/11/2026 → 29/12/2026 |
| Sevrage / début engraissement | mise bas + 35 j | 30/10/2026 → 04/12/2026 |
| Vente | mise bas + 10 semaines | 30/10/2026 → 08/01/2027 |

## Indicateurs
- Fertilité = palpations positives ÷ femelles saillies (cible 85 %)
- Fécondité = mises bas effectives ÷ palpations positives (cible 80 %)
- Décision : ces définitions font foi ; les libellés inversés de l'Excel sont corrigés à l'import.
- Mortalité : maternité (0-35 j) ≤ 10 %, engraissement ≤ 5 %
- Portée minimale rentable : 8 lapereaux

## Rationnement (g/jour)
Femelle vide 100 · gestante 150 · allaitante 250 · engraissement 400 → 480 en fin de période.

## Anomalies de l'Excel à corriger à l'import
- Couleur d'A1 différente entre Saillis (Blanche) et Mises bas (Papillon noir).
- Dates de mise bas incohérentes entre les deux feuilles (A1 : 17/11 vs 30/10).
- Lignes vides avec dates 1900 et montants négatifs (formules non protégées).
