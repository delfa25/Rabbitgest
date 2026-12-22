# Sécurité — checklist vivante
- [x] Argon2 pour les mots de passe · [x] JWT 15 min + refresh rotatif HttpOnly
- [x] `elevage_id` filtré sur auth/employés/lapins/reproduction/engraissement/ventes/parametres/depenses/dashboard/export/import/audit, tests anti-IDOR sur chaque module (à maintenir sur chaque futur endpoint)
- [x] Rate limiting /auth · [x] CORS strict (`CORS_ORIGINS` configuré par env) · [x] Swagger désactivé hors dev (fait)
- [x] En-têtes de sécurité API (fait) et front (CSP au build + preview/dev headers)
- [x] Uploads : magic bytes, taille, ré-encodage, EXIF supprimé, nom aléatoire
- [x] Secrets hors Git (gitleaks en CI) · [ ] Dépendances auditées (pip-audit, npm audit en CI)
- [x] Sauvegardes chiffrées + script de test de restauration (`scripts/backup_postgres.sh`, `test_backup_restore.sh`)
- [x] 2FA TOTP (secret chiffré Fernet) + journal d'audit (`audit_log`)
Référentiel : OWASP ASVS niveau 2 (`docs/OWASP_ASVS_REVIEW.md`).
