# AGENTS.md — contexte partagé pour tous les agents IA

Projet : application web de suivi d'élevage de lapins (cuniculture).
Porteur : débutant en cours d'apprentissage → **expliquer le "pourquoi"** de chaque choix.

## Stack
- Backend : Python 3.12, FastAPI, SQLAlchemy 2, Alembic, PostgreSQL 16 (`backend/`)
- Frontend : React 18 + TypeScript + Vite (`frontend/`)
- Déploiement : Docker (homelab via Compose, cloud via Render/Vercel/Supabase)

## Commandes
- `make setup` puis `make test` · `make lint` · `make audit` · `make up` (Docker)
- Backend seul : `cd backend && .venv/bin/pytest -q`

## Architecture (ne pas contourner)
`routes (app/api)` → `services` → `repositories/modèles (app/db)`. Les règles métier pures
vivent dans `app/domain/` (aucune dépendance à FastAPI ni à la base) et sont testées.
Les règles des 10 commandements sont dans `app/domain/rules.py` : **ne jamais les coder en dur ailleurs**.

## Règles de sécurité (non négociables)
1. Chaque table métier porte `elevage_id` ; chaque requête filtre dessus (anti-IDOR).
2. Aucun secret dans Git. Configuration par variables d'environnement (`app/core/config.py`).
3. Toute entrée passe par un schéma Pydantic. Pas de SQL concaténé.
4. Uploads d'images : type réel vérifié, taille limitée, ré-encodage, nom aléatoire.
5. Toute évolution de schéma passe par une migration Alembic.

## Méthode de travail
- Une tâche = une branche = une PR. Lire `docs/ROADMAP.md` pour savoir où on en est.
- Écrire le test d'abord quand c'est de la logique métier.
- La CI doit être verte avant fusion. Ne jamais désactiver un test ou une règle de lint pour "passer".
- Mettre à jour `docs/ROADMAP.md` (cocher) et `docs/adr/` pour toute décision structurante.
