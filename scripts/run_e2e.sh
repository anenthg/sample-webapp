#!/usr/bin/env bash
# Run Playwright against a fresh, migrated, seeded e2e database with the production config.
set -euo pipefail

: "${E2E_DATABASE_URL:?E2E_DATABASE_URL must be set}"
export DATABASE_URL="$E2E_DATABASE_URL"
export FLASK_CONFIG=production
# Throwaway values for this run only.
export SECRET_KEY="${E2E_SECRET_KEY:-$(python3 -c 'import secrets; print(secrets.token_hex(32))')}"
export SEED_PASSWORD="${SEED_PASSWORD:-$(python3 -c 'import secrets; print(secrets.token_urlsafe(12))')}"

uv run flask --app app db downgrade base >/dev/null 2>&1 || true
uv run flask --app app db upgrade
uv run python scripts/seed.py
npx playwright test "$@"
