# ADR 0002 — Authentification JWT + Refresh rotatif et droits par module

Statut : accepté.

## Contexte
L'application doit sécuriser les sessions (sans exposer le jeton durable au JavaScript) et permettre à l'administrateur d'un élevage d'ajouter des employés (`eleveur`, `lecteur`) avec des droits précis sur chaque module fonctionnel.

## Décisions
1. **Double jeton (JWT court + refresh rotatif)** :
   - Jeton d'accès JWT signé en HS256 (durée 15 min) conservé uniquement en mémoire côté React (`Authorization: Bearer ...`), jamais dans `localStorage`.
   - Jeton de rafraîchissement opaque (384 bits aléatoires) envoyé dans un cookie `HttpOnly`, `SameSite=Lax`, `Path=/api/auth`, `Secure` hors `dev`.
   - En base (`refresh_token`), seule l'empreinte SHA-256 est stockée : à chaque `/api/auth/refresh`, l'ancien jeton est révoqué et remplacé. Si un jeton déjà révoqué est rejoué, tous les jetons actifs de l'utilisateur sont révoqués immédiatement.
2. **Permissions par module (`utilisateur_permission`)** :
   - Chaque employé reçoit des droits `aucun`, `lecture` ou `ecriture` par module (`lapins`, `reproduction`, `engraissement`, `ventes`, `depenses`, `parametres`).
   - L'administrateur possède automatiquement l'accès complet (`ecriture`) sur tous les modules, y compris `employes`.
   - Un compte `lecteur` est limité à `lecture` ou `aucun`.
   - Table relationnelle dédiée portant `elevage_id` pour garantir la compatibilité identique entre PostgreSQL 16 (prod) et SQLite (tests) et le filtrage anti-IDOR.
3. **Limitation de débit sur `/api/auth/*`** :
   - Fenêtre glissante en mémoire (20 requêtes/minute par IP et route), remplaçable par Redis en déploiement multi-workers.
