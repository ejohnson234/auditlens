source .venv/bin/activate
if [ -f .env ]; then
  source .env
  export DATABASE_URL="postgresql+psycopg://postgres:${POSTGRES_PASSWORD}@127.0.0.1:55432/${AUDITLENS_DB:-postgres}"
fi
