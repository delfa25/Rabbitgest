# Audit de sécurité OWASP ASVS (Niveau 2) & Revue croisée

Dernière vérification : Phase 7 (Durcissement).

## 1. Contrôles vérifiés dans le code

| Chapitre ASVS | Exigence | Implémentation vérifiée | Statut |
|---|---|---|---|
| V2 Authentification | Hachage fort des mots de passe | `argon2-cffi` (Argon2id RFC 9106), longueur 12..128 car., rehash auto à la connexion (`app/core/security.py`) | ✅ |
| V2 Authentification | Double facteur (2FA TOTP) | TOTP RFC 6238 (`pyotp`), secret chiffré au repos avec Fernet dérivé de `SECRET_KEY`, activation/désactivation vérifiées (`POST /api/auth/2fa/*`) | ✅ |
| V2 / V3 Sessions | Jetons courts + révocation | JWT HS256 15 min en mémoire React + refresh token opaque (384 bits) en cookie `HttpOnly` `SameSite=Lax` `Path=/api/auth` stocké haché SHA-256 avec détection de réutilisation | ✅ |
| V2 / V11 Anti-brute-force | Limitation de débit | `RateLimiter` (20 req/min/IP/route) sur `/register`, `/login`, `/refresh`, `/2fa/enable`, `/2fa/disable` | ✅ |
| V4 Contrôle d'accès | Isolation multi-tenant (anti-IDOR) | Toutes les tables métier portent `elevage_id`; toutes les requêtes filtrent sur `elevage_id`; tests anti-IDOR dédiés par module (`users`, `lapins`, `reproduction`, `engraissement`, `ventes`, `depenses`, `export`, `import`, `audit`) | ✅ |
| V4 Contrôle d'accès | Moindre privilège | Droits granulaires par module (`aucun`/`lecture`/`ecriture`), gestion employés/audit/import Excel réservée au rôle `admin` via `require_admin` | ✅ |
| V5 Validation | Entrées & anti-injection SQL | Schémas Pydantic stricts sur chaque endpoint, ORM SQLAlchemy paramétré (zéro SQL concaténé) | ✅ |
| V5 / V12 Uploads | Photos sécurisées | Taille ≤ 5 Mio, magic bytes vérifiés via Pillow (`JPEG/PNG/WEBP`), limite 25 Mpx, ré-encodage WebP sans EXIF, nom aléatoire UUID, lecture authentifiée | ✅ |
| V12 Excel | Export & Import durcis | `sanitize_excel_cell` contre injection de formules (`=`, `+`, `-`, `@`), vérification magic bytes ZIP/XLSX, mode `read_only=True, data_only=True` | ✅ |
| V7 Journalisation | Journal d'audit | Table `audit_log` + `GET /api/audit` (admin uniquement) traçant inscriptions, connexions, échecs, 2FA, gestion employés, paramètres, imports/exports | ✅ |
| V14 Configuration | En-têtes & secrets | Swagger désactivé hors `dev`, refus de `SECRET_KEY` par défaut ou < 32 car. hors `dev`, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, `Cache-Control: no-store`, CSP front injectée au build | ✅ |
| V10 / Sauvegardes | Sauvegarde & restauration | `scripts/backup_postgres.sh` (AES-256 optionnel), `restore_postgres.sh`, `test_backup_restore.sh` | ✅ |

## 2. Points d'attention restants pour la mise en production (Phase 8)

1. **TLS / HTTPS obligatoire** : en `env != dev`, le cookie `refresh_token` active `Secure=True`. Le reverse-proxy (Caddy en homelab, Render/Vercel en cloud) doit servir uniquement en HTTPS.
2. **Rate limiter distribué** : `auth_rate_limiter` est en mémoire locale (adapté à 1 worker Uvicorn). Si plusieurs workers/réplicas sont lancés en production, basculer sur un backend Redis.
3. **Test de restauration en conditions réelles** : exécuter `make test-backup` (ou `bash scripts/test_backup_restore.sh`) sur l'hôte Docker PostgreSQL une fois l'environnement de prod monté.

## 3. Protocole de revue croisée par un second modèle d'IA

Conformément à `docs/AGENTS_WORKFLOW.md`, soumettre la branche avant fusion à un second modèle d'IA (ex. Claude, Codex, Gemini) avec ce prompt d'audit :

> « Lis `AGENTS.md`, `docs/SECURITY.md` et `docs/OWASP_ASVS_REVIEW.md`, puis inspecte les routes dans `backend/app/api/`, les services dans `backend/app/services/` et `frontend/src/api/client.ts`. Vérifie qu'aucun endpoint ne contourne le filtre `elevage_id`, qu'aucun secret/token n'est persisté dans `localStorage` ou loggué, et liste toute faille ou régression potentielle. »
