#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source env.sh
if [[ -f .env ]]; then
  docker compose up -d --wait
  for i in {1..30}; do
    if docker compose exec -T db pg_isready -U postgres -h 127.0.0.1 >/dev/null; then break; fi
    sleep 1
  done
fi
(cd backend && alembic upgrade head && python seed.py && python simulation.py)
(cd backend && exec uvicorn api:app --host 0.0.0.0 --port 8000) &
api=$!
trap 'kill "$api" 2>/dev/null || true' EXIT
cd frontend
npm run dev
