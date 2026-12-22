.PHONY: up down setup test lint audit migrate migration backup test-backup

up:        ## Lance db + api + front en Docker
	docker compose up --build
down:
	docker compose down
setup:     ## Installe les dépendances en local (sans Docker)
	cd backend && python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
	cd frontend && npm install
test:      ## Tests backend + typage frontend
	cd backend && .venv/bin/pytest -q
	cd frontend && npm run typecheck
lint:
	cd backend && .venv/bin/ruff check .
audit:     ## Vulnérabilités des dépendances
	cd backend && .venv/bin/pip-audit
	cd frontend && npm audit --audit-level=high
migrate:   ## Applique les migrations (dans le conteneur backend)
	docker compose exec backend alembic upgrade head
migration: ## Génère une migration : make migration m="ajout lapin"
	docker compose exec backend alembic revision --autogenerate -m "$(m)"
backup:    ## Sauvegarde PostgreSQL (chiffrée si BACKUP_PASSPHRASE est défini)
	bash scripts/backup_postgres.sh
test-backup: ## Vérifie sauvegarde + restauration dans une base temporaire
	bash scripts/test_backup_restore.sh
