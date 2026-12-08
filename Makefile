# Argos development tasks. Synthetic data only (CLAUDE.md; D-016).
SHELL := /bin/bash
DEV_DIR := deploy/dev
COMPOSE := docker compose -f $(DEV_DIR)/compose.yaml --env-file $(DEV_DIR)/.env
PY := backend/.venv/bin/python

.PHONY: drill dev-env db-up db-down db-reset backend-install migrate test-backend lint-backend openapi frontend-install test-frontend

dev-env:  ## Generate deploy/dev/.env with random development passwords (never committed)
	@if [ -f $(DEV_DIR)/.env ]; then echo "$(DEV_DIR)/.env exists"; else \
	  { for v in MYSQL_ROOT_PASSWORD ARGOS_DB_APP_PASSWORD ARGOS_DB_MIGRATE_PASSWORD ARGOS_DB_BACKUP_PASSWORD ARGOS_SECRET_KEY ARGOS_THROTTLE_KEY; do \
	      echo "$$v=$$(openssl rand -hex 24)"; done; echo "ARGOS_DB_PORT=3307"; } > $(DEV_DIR)/.env; \
	  chmod 600 $(DEV_DIR)/.env; echo "wrote $(DEV_DIR)/.env"; fi
	@# Field-encryption key (I-2): added to an existing .env when missing.
	@grep -q '^ARGOS_FIELD_KEYS=' $(DEV_DIR)/.env || { echo "ARGOS_FIELD_KEYS=dev1:$$(openssl rand -hex 32)" >> $(DEV_DIR)/.env; echo "added ARGOS_FIELD_KEYS"; }
	@# Purge-ledger key (I-10) for the development server's ledger in deploy/dev/var/, which
	@# belongs with the development database: after `make db-reset`, delete deploy/dev/var too.
	@grep -q '^ARGOS_LEDGER_KEY=' $(DEV_DIR)/.env || { echo "ARGOS_LEDGER_KEY=$$(openssl rand -hex 32)" >> $(DEV_DIR)/.env; echo "added ARGOS_LEDGER_KEY"; }

db-up:
	$(COMPOSE) up -d --wait mysql

db-down:
	$(COMPOSE) down

db-reset:  ## Destroys the development database volume (synthetic data only)
	$(COMPOSE) down -v

backend-install:
	python3.13 -m venv backend/.venv
	$(PY) -m pip install -q --upgrade pip
	$(PY) -m pip install -q -e 'backend[dev]'

migrate:
	set -a; source $(DEV_DIR)/.env; set +a; cd backend && .venv/bin/alembic upgrade head

lint-backend:
	cd backend && .venv/bin/ruff check . && .venv/bin/ruff format --check . && .venv/bin/mypy src && .venv/bin/lint-imports

test-backend:
	set -a; source $(DEV_DIR)/.env; set +a; cd backend && .venv/bin/pytest

openapi:  ## Write the OpenAPI document and regenerate the frontend client types
	cd backend && .venv/bin/python -m argos.api.openapi_export ../frontend/src/api/openapi.json
	cd frontend && npm run generate:api

frontend-install:
	cd frontend && npm install

test-frontend:
	cd frontend && npm run lint && npm run typecheck && npm test -- --run

drill:  ## The I-10 operations drill: production-like stack, staging over SSH, a restore (Docker)
	deploy/drill/run-drill.sh
