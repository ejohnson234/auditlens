# Reproduce the workspace

Run ./install.sh then ./dev.sh at the checkout root. See the README for optional PostgreSQL provisioning. A root .env enables the supplied Docker database. Keep the generated password aligned with the persistent volume. Without that file, use an exported DATABASE_URL or the default backend/audit.db. A PostgreSQL URL uses the postgresql+psycopg driver. Run source env.sh in Bash before manual commands from the root.

The development script starts Compose when configured, migrates, regenerates demo files, reuses a matching batch, seeds a run when absent, and starts Uvicorn on 8000 and Vite on 5173. Reuse the existing isolated checkout. Frontend requests go through /api. Set __VITE_ADDITIONAL_SERVER_ALLOWED_HOSTS to the specific trusted preview hostname if needed. Avoid wildcard host access. The UI uses the key file described in the README. A missing key creates a separate engagement on reseeding.

```bash
source env.sh
(cd backend && alembic upgrade head && python seed.py && python experiment.py)
(cd backend && ruff check --select E4,E7,E9,F *.py && ruff format --check *.py && pytest -q)
(cd frontend && npm test && npm run build)
# With dev servers running, principal demo in batch 1 and /usr/bin/chromium
(cd frontend && node smoke.mjs)
```

TEST_IMPORT=1 node smoke.mjs additionally creates a new two-line batch, runs detection and records a selection. Browser checks regenerate screenshots. CI checks SQLite migrations, backend tests, demo and experiment, Vitest, TypeScript and production build. The PostgreSQL job also migrates a fresh Compose database and repeats pytest in isolated test schemas. Browser checks run locally.

Milestone 1 results were 20 passing backend tests and 3 passing frontend tests. Chromium passed sign-in, dashboard, drilldown, export, reconciliation, import, detection, decision and queue checks. TestClient emitted an httpx deprecation warning. Vite reported bundle size and dependency directive warnings. Check hosted CI separately.

For 1.1 use `TEST_POSTGRES_URL="$DATABASE_URL" pytest -q` from backend with a PostgreSQL test database and schema creation privileges. With both servers running, execute `node assurance.mjs` in frontend after dev.sh has generated demo/monthly. On repeat supply MONTHLY_ID with the existing monthly batch ID. The script adds a run, checks Excel and saves actual screenshots. The optional ignored frontend/.env.local accepts AUDITLENS_HOST for the exact preview hostname. With Compose, AUDITLENS_DB can select an already provisioned database. Defaults remain unchanged. See the [report](MILESTONE_1_1.md) for current results.
