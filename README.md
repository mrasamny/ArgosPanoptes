# Argos Program Assessment

Academic program assessment for Delaware State University. Project documentation is in
[`docs/`](docs/README.md); the current state is in [`docs/PROJECT_STATUS.md`](docs/PROJECT_STATUS.md).

**Synthetic data only** in development and tests. Never put real student data in this repository
or on a development machine.

## Development quick start

Needs Docker, Python 3.13 and Node.js 22.12 or later.

```sh
make dev-env           # random development passwords in deploy/dev/.env (never committed)
make db-up             # MySQL 8.4 (development configuration)
make backend-install   # backend/.venv
make migrate           # Alembic 0001 (schema, triggers, grants) and 0002 (reference data)
make test-backend      # pytest against a test database rebuilt from empty
make lint-backend      # ruff, mypy --strict, import-linter
make frontend-install
make test-frontend     # ESLint, tsc, Vitest
cd frontend && npx playwright test   # end-to-end with axe-core; starts the API and Vite
```

Run the app locally (plain HTTP is allowed on localhost in development only):

```sh
set -a; . deploy/dev/.env; set +a
ARGOS_ENV=development backend/.venv/bin/flask --app 'argos.api:create_app()' run --port 5050
cd frontend && npm run dev      # http://localhost:5173
```

Create a development account with `backend/.venv/bin/argos-break-glass` (with the
`.env` loaded), or `tools/e2e_user.py`.

`make openapi` regenerates the OpenAPI document and the frontend's API types after an
API change; CI fails if they drift.
