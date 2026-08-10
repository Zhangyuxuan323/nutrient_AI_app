#!/bin/sh
set -eu
export PYTHONPATH=/app/services/api
alembic upgrade head
exec uvicorn foodtaste_api.main:app --host 0.0.0.0 --port 8000
