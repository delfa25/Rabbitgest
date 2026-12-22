# Feuille de route

Légende : `[x]` fait · `[ ]` à faire. Chaque phase "## Phase N" devient une issue GitHub
via `scripts/roadmap_to_issues.sh`.

## Phase 0 — Fondations

- [X] Dépôt, structure backend/frontend/docs
- [X] Docker Compose (db + api + front), Makefile
- [X] Règles des 10 commandements codées et testées (`app/domain`)
- [X] CI (lint, tests, audit, gitleaks), Dependabot
- [X] AGENTS.md / CLAUDE.md
- [X] Lancer `make up` et vérifier http://localhost:5173
- [X] Initialiser Git, pousser sur GitHub (pensez à `pre-commit install` en local si souhaité)

## Phase 1 — Authentification

- [X] Modèles `utilisateur`, `elevage` + 1re migration Alembic
- [X] Inscription (`POST /api/auth/register`), hachage Argon2
- [X] Connexion (`POST /api/auth/login`)
- [X] JWT d'accès court (15 min) + refresh token rotatif en cookie HttpOnly
- [X] Rôles (`admin`, `éleveur`, `lecteur`) + droits par module attribués aux employés (`POST/GET/PATCH /api/users`)
- [X] Limitation de débit sur /auth/*
- [X] Pages React : connexion, inscription, route protégée, gestion des employés

## Phase 2 — Lapins

- [X] Modèle `lapin` (code, sexe, race, couleur, naissance, mère, père, statut)
- [X] CRUD API filtré par `elevage_id` + tests anti-IDOR
- [X] Upload de photo sécurisé (magic bytes, taille, ré-encodage, EXIF supprimé)
- [X] Pages React : liste, fiche, formulaire, arbre généalogique

## Phase 3 — Reproduction

- [X] Modèles `saillie`, `palpation`, `mise_bas`, `portee`
- [X] Dates calculées via `app/domain/reproduction.py`
- [X] Statut de la femelle mis à jour automatiquement (vide/gestante/allaitante)
- [X] Vérification du ratio 7 femelles pour 1 mâle

## Phase 4 — Engraissement et ventes

- [X] Sevrage (J+35), pesées, mortalité par portée
- [X] Rationnement calculé par statut
- [X] Ventes (≥ 10 semaines)
- [X] Table `parametre` : 10 commandements modifiables par élevage

## Phase 5 — Dépenses et tableau de bord

- [X] Modèle `depense` (+ types, intervalle entre achats)
- [X] KPI : fertilité, fécondité, taille de portée, mortalité, cycle vs cibles
- [X] Rentabilité (dépenses / lapins vendus)
- [X] Alertes : palpation, boîte à nid, mise bas, sevrage, vente

## Phase 6 — export sous format Excel

- [X] Script d'export de `Suivie_lapin.xlsx` avec contrôle de cohérence (couleurs, dates)
- [X] Endpoints API (`/api/export/excel`, `/api/export/coherence`) et bouton sur le tableau de bord
- [X] Import Excel sécurisé + téléchargement du modèle (réservés admin, raccourci caché `Ctrl+Alt+Shift+I`)

## Phase 7 — Durcissement

- [X] 2FA TOTP, journal d'audit, en-têtes de sécurité côté front (CSP)
- [X] Checklist OWASP ASVS (`docs/OWASP_ASVS_REVIEW.md`) — revue croisée prête à lancer sur un second modèle
- [X] Sauvegardes Postgres automatisées + script de test de restauration (`scripts/`)

## Phase 8 — Déploiement

- [ ] Homelab : Compose prod + Caddy (HTTPS) + Cloudflare Tunnel ou Tailscale
- [ ] Cloud : front sur Vercel, API sur Render, Postgres/Storage sur Supabase
- [ ] Profils de config `homelab` / `cloud`, même image Docker
