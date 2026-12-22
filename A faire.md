Je veux mettre en place un site web qui me permettra de suivre ma cuniculture. tu retrouveras ici quelques donnees dans le fichier excel. Allant de la connexion a la creation d'utilisateur, de lapins avec ajout d'image, au suivie complet comme sur le excels, avec les 10 commandements. j'aimerais le developper de A a Z, mais on pourrais cas meme mettre en place un env de developpement agentic (multi-ia pas seulement claude). Une securite renforcer. architecture BD->API->Frontend. Tu me proposeras les langages possible, mais la fesabilite avec springboot et angular pour me permettre d'apprendre le developpement dans ces langages. j'aimerais l'heberger sur mon homelab mais aussi sur des plateforme gratuite comme vercel, supabase, render, etc.
Feuille de route
Fondations : dépôt, Docker Compose, Postgres, Flyway, AGENTS.md, CI.
Authentification : inscription, connexion, rôles, refresh token.
Lapins : CRUD, photo, généalogie.
Reproduction : saillie, palpation, mise bas, portée, avec dates calculées.
Engraissement et ventes : sevrage, pesées, rationnement, mortalité.
Dépenses et tableau de bord : KPI face aux 10 commandements, alertes.
Durcissement et déploiement : audit de sécurité, déploiement homelab puis cloud.
Import de votre Excel existant.
va pour Django/FastAPI + React/Vue, Guide moi ainsi pour tout. commencons par la mise en place de l'environnement de developpement et le calage de la feuille de route dans le code
Je crée le dépôt complet : structure, outillage, règles métier codées avec tests, feuille de route et configuration pour les agents IA. Pour avancer, je pars sur FastAPI + React (TypeScript) + PostgreSQL. FastAPI est plus explicite que Django et vous apprendrez mieux la séparation BD → API → front. Dites-moi si vous préférez Django ou Vue.

Le dépôt cuniculture.zip est prêt. J'ai exécuté les 12 tests du backend, le lint (ruff) et le build du frontend dans mon environnement : tout passe. Je n'ai pas pu lancer docker compose ici, donc le premier make up sera votre vrai test.

Ce que contient le dépôt
Backend FastAPI : une route /api/health, une configuration par variables d'environnement, des en-têtes de sécurité, Swagger désactivé hors développement et Alembic prêt pour les migrations. L'application refuse de démarrer hors dev avec le secret par défaut.
Frontend React + TypeScript (Vite) : une page qui interroge l'API et affiche son état. Le proxy de dev évite les problèmes de CORS.
Les 10 commandements en code : rules.py contient les paramètres (ratio 7:1, gestation, sevrage à 35 j, rations, etc.) et reproduction.py les calculs. Les tests reprennent vos lignes réelles de l'Excel : saillie du 18/10 → mise bas du 17/11, sevrage et vente de A1, A2 et A3 retombent sur vos dates.
Feuille de route dans le dépôt : docs/ROADMAP.md découpe le projet en phases 0 à 8 avec des cases à cocher. scripts/roadmap_to_issues.sh crée une issue GitHub par phase.
Environnement multi-IA : AGENTS.md (contexte commun à toutes les IA, avec les règles de sécurité), CLAUDE.md qui le référence, et docs/AGENTS_WORKFLOW.md pour les rôles (implémenter, relire, auditer).
Qualité et sécurité : CI GitHub Actions (lint, tests, pip-audit, npm audit, gitleaks), Dependabot et pre-commit.
Documentation : spécification métier, modèle de données cible, checklist de sécurité et décision d'architecture sur le choix de la stack.
À faire de votre côté (phase 0)
Décompressez, puis cp .env.example .env et make up. Vérifiez que http://localhost:5173 affiche « ✅ ok ».
git init, premier commit, dépôt GitHub, pre-commit install.
make test en local, pour voir la CI en vert avant de continuer.
Je garde ma logique pour les taux :

Fertilité = palpations positives ÷ femelles saillies (cible 85 %)
Fécondité = mises bas ÷ palpations positives (cible 80 %)
oui on garde cette logique mais l'admin doit pouvoir ajouter ses employes avec des droits sur les modules qu'il les attribura. donne moi les code test json a mettre dans bruno pour faire les tests

voici l'historique de base et dans ce projet ce trouve le debut jusqua l'implementation de l'auth. verifier puis poursuivons. guide moi comme dit en repectant tout ce qui est demander.

navbar vertical avec nom de la ferme comme logo et deconnexion, nav horizontal avec nom de la personne connecter. code couleur a adapter en fonction de 

* **Teinte dominante (dos et flancs) :** `#B85D19` (Fauve roux classique)
* **Nuance plus chaude / dorée :** `#C66B27` (Roux orangé lumineux)
* **Nuance plus foncée / ombrée :** `#9A4712` (Brun cuivré intense)
* **Zones plus claires (ventre et intérieur des pattes) :** `#E3A869` (Beige fauve clair)

* **Navbar verticale (Sidebar) :** Fond en **brun cuivré intense (`#9A4712`)** (ou un ton encore légèrement assombri `#7A360B` pour le contraste) avec du texte blanc cassé (`#FFFDFB`).
* **Élément actif / Survol (Hover) :** **Fauve roux classique (`#B85D19`)** ou **roux orangé lumineux (`#C66B27`)** pour mettre en évidence la page en cours.
* **Navbar horizontale (Header) :** Fond blanc pur (`#FFFFFF`) avec une bordure inférieure fine en **beige fauve clair (`#E3A869`)** pour faire le rappel de couleur en douceur.
* **Zone de contenu principal :** Fond gris très clair chaud (`#F9F6F2`) pour faire ressortir vos tableaux et graphiques.

---
