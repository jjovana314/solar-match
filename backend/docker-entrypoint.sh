#!/bin/sh
set -e

# Bring the database schema up to date before serving requests.
alembic upgrade head

# Optional demo accounts and data (idempotent); enabled in docker-compose.yml.
if [ "$SEED_DEMO_DATA" = "true" ]; then
    python -m app.seed
fi

exec "$@"
