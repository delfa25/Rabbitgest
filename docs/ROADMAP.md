# Feuille de route

Légende : `[x]` fait · `[ ]` à faire. Chaque phase "## Phase N" devient une issue GitHub
via `scripts/roadmap_to_issues.sh`.

## Phase 0 — Fondations
- [x] Dépôt, structure backend/frontend/docs
- [x] Docker Compose (db + api + front), Makefile
- [x] Règles des 10 commandements codées et testées (`app/domain`)
- [x] CI (lint, tests, audit, gitleaks), Dependabot
- [x] AGENTS.md / CLAUDE.md
- [x] Lancer `make up` et vérifier http://localhost:5173
- [ ] Initialiser Git, pousser sur GitHub, activer `pre-commit install`

## Phase 1 — Authentification
- [x] Modèles `utilisateur`, `elevage` + 1re migration Alembic
- [x] Inscription (`POST /api/auth/register`), hachage Argon2
- [ ] Connexion (`POST /api/auth/login`)
- [ ] JWT d'accès court (15 min) + refresh token rotatif en cookie HttpOnly
- [ ] Rôles : admin, éleveur, lecteur
- [ ] Limitation de débit sur /auth/*
- [ ] Pages React : connexion, inscription, route protégée

## Phase 2 — Lapins
- [ ] Modèle `lapin` (code, sexe, race, couleur, naissance, mère, père, statut)
- [ ] CRUD API filtré par `elevage_id` + tests anti-IDOR
- [ ] Upload de photo sécurisé (magic bytes, taille, ré-encodage, EXIF supprimé)
- [ ] Pages React : liste, fiche, formulaire, arbre généalogique

## Phase 3 — Reproduction
- [ ] Modèles `saillie`, `palpation`, `mise_bas`, `portee`
- [ ] Dates calculées via `app/domain/reproduction.py`
- [ ] Statut de la femelle mis à jour automatiquement (vide/gestante/allaitante)
- [ ] Vérification du ratio 7 femelles pour 1 mâle

## Phase 4 — Engraissement et ventes
- [ ] Sevrage (J+35), pesées, mortalité par portée
- [ ] Rationnement calculé par statut
- [ ] Ventes (≥ 10 semaines)
- [ ] Table `parametre` : 10 commandements modifiables par élevage

## Phase 5 — Dépenses et tableau de bord
- [ ] Modèle `depense` (+ types, intervalle entre achats)
- [ ] KPI : fertilité, fécondité, taille de portée, mortalité, cycle vs cibles
- [ ] Rentabilité (dépenses / lapins vendus)
- [ ] Alertes : palpation, boîte à nid, mise bas, sevrage, vente

## Phase 6 — Import de l'Excel existant
- [ ] Script d'import de `Suivie_lapin.xlsx` avec contrôle de cohérence (couleurs, dates)

## Phase 7 — Durcissement
- [ ] 2FA TOTP, journal d'audit, en-têtes de sécurité côté front (CSP)
- [ ] Revue de sécurité croisée par un second modèle d'IA, checklist OWASP ASVS
- [ ] Sauvegardes Postgres automatisées + test de restauration

## Phase 8 — Déploiement
- [ ] Homelab : Compose prod + Caddy (HTTPS) + Cloudflare Tunnel ou Tailscale
- [ ] Cloud : front sur Vercel, API sur Render, Postgres/Storage sur Supabase
- [ ] Profils de config `homelab` / `cloud`, même image Docker
