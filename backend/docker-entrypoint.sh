#!/bin/sh
set -e

# Bring the database schema up to date before serving requests.
alembic upgrade head

exec "$@"
