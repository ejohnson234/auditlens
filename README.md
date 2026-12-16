# auditlens
Audit analytics and continuous risk monitoring platform featuring journal-entry testing, explainable anomaly detection, internal control analysis, and automated audit workpapers.

## Journal testing foundation

AuditLens helps a reviewer check that a ledger extraction agrees with its source, identify unusual journals and record why an entry merits further testing. The seed preserves Northstar’s FY 2025 USD ledger. Monthly imports support separate entities, ledgers and functional currencies. Use synthetic data only.

![Engagement overview](docs/overview.png)

### Run locally

Use Bash, uv, Python 3.12, Node 24 and optionally Docker Compose. From the repository root run

```bash
./install.sh
# Optional PostgreSQL setup for a new checkout. Skip for SQLite.
(umask 077; test -e .env || echo POSTGRES_PASSWORD=$(openssl rand -hex 24) > .env)
./dev.sh
```

Open port 5173 and enter the locally generated key stored in backend/demo.key. Keep this bearer credential private. The development server proxies /api to port 8000. PostgreSQL binds to loopback only. See [development](docs/DEVELOPMENT.md) for tests and configuration.

1. Compare the 50,000 journals and 104,201 lines in ledger.csv with the reconciliation schedule. Both sides total $514,522,162.04. A balanced ledger can still omit entire transactions.
2. Open a high-priority journal and inspect its lines, source rows, rule contributions and peer median. Save a selection rationale, then find it in Investigations.
3. Adjust the detection policy and run again. Prior decisions remain attached to their original run. Export the selected run as JSON or Excel.
4. Import examples/ledger.csv with examples/controls.json, inspect the schedule and run detection. Without controls the interface identifies source coverage as unverified.

FastAPI, SQLAlchemy and Alembic manage transactional imports and versioned analyses. React, TypeScript, Vite and Recharts present server-side results. On one synthetic population the rules surfaced 449 injected examples in 1,020 selections at 40 points. Amount alone found more injections in the top 100. Neither method establishes fraud.

### Guides

- [Architecture](docs/ARCHITECTURE.md), [data dictionary](docs/DATA_DICTIONARY.md), [API](docs/API.md), [integration contracts](docs/INTEGRATION_CONTRACTS.md)
- [Audit approach](docs/AUDIT_METHODOLOGY.md), [rules](docs/RISK_SCORING.md), [statistics](docs/STATISTICAL_METHODOLOGY.md), [generation](docs/SYNTHETIC_DATA.md)
- [Evaluation](docs/MODEL_EVALUATION.md), [benchmarks](docs/PERFORMANCE.md), [security](docs/SECURITY.md), [limitations](docs/LIMITATIONS.md), [roadmap](docs/ROADMAP.md)

### Milestone 1.1

Read the [development report](docs/MILESTONE_1_1.md) for the ten holdouts, retrospective comparison, measurements and remaining gaps.

- Import `backend/demo/monthly/ledger.csv` and `controls.json` together. Expand an account status to inspect the source controls. Run policy 1.1 and filter the explorer by R012.
- Open Evaluation for the stored synthetic results. Change the seed and ranking or download all split results.
- For individual sign-in follow [security setup](docs/SECURITY.md). Creating the first member disables the shared key for that engagement.
