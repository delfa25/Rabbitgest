# Sécurité — checklist vivante
- [ ] Argon2 pour les mots de passe · [ ] JWT 15 min + refresh rotatif HttpOnly
- [ ] `elevage_id` filtré partout, test anti-IDOR par endpoint
- [ ] Rate limiting /auth · [ ] CORS strict · [ ] Swagger désactivé hors dev (fait)
- [ ] En-têtes de sécurité API (fait) et front (CSP)
- [ ] Uploads : magic bytes, taille, ré-encodage, EXIF supprimé, nom aléatoire
- [ ] Secrets hors Git (gitleaks en CI) · [ ] Dépendances auditées (pip-audit, npm audit)
- [ ] Sauvegardes chiffrées + test de restauration
Référentiel : OWASP ASVS niveau 2.
