# ADR 0001 — Choix de la stack
Statut : accepté.
Choix : FastAPI + SQLAlchemy + Alembic + PostgreSQL ; React + TypeScript + Vite.
Pourquoi : architecture BD → API → front explicite, typage fort des deux côtés,
documentation OpenAPI automatique, déploiement simple sur homelab comme sur le cloud gratuit.
Alternatives écartées : Spring Boot + Angular (plus lourd à héberger gratuitement),
Django (admin et auth intégrés, mais moins formateur sur la séparation des couches).
Réversible : les règles métier sont dans `app/domain/`, indépendantes du framework.
