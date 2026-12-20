# Single entry point for local development and CI. `make check` runs every gate in the
# same order as .github/workflows/gates.yml. This file is code-owned: agents must not edit it.

SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c
.DEFAULT_GOAL := help

# Gate settings (changing these is a gate-config change: needs a code-owner override).
COV_MIN := 80
MIN_SECURITY_TESTS := 15
SEMGREP_CONFIGS := --config p/python --config p/flask --config p/javascript
GATE_BASE ?= origin/main

# Load local .env if present (CI provides env vars directly).
ifneq (,$(wildcard .env))
include .env
export
endif

.PHONY: help setup db-up db-down migrate seed run test check \
        gate-lint gate-types gate-tests gate-security gate-sast gate-audit gate-web gate-e2e gate-integrity

help:            ## List targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-16s %s\n", $$1, $$2}'

setup:           ## Install Python and Node dev dependencies from lockfiles
	uv sync --frozen
	npm ci
	npx playwright install chromium

db-up:           ## Start local Postgres (127.0.0.1:5434)
	docker compose up -d --wait db

db-down:
	docker compose down

migrate:         ## Apply migrations to DATABASE_URL
	uv run flask --app app db upgrade

seed:            ## Create the demo user and synthetic tasks
	uv run python scripts/seed.py

run:             ## Dev server on 127.0.0.1 only
	uv run flask --app app run --host 127.0.0.1 --port 5000

test:            ## Quick pytest run (no gates)
	uv run pytest -q

check:           ## Run every gate, in CI order
	@./scripts/run_gates.sh

# --- Gates (each is also a separate CI step) ---------------------------------------

gate-lint:       ## 1. Ruff lint + format check
	uv run ruff check .
	uv run ruff format --check .

gate-types:      ## 2. ty type check
	uv run ty check

gate-tests:      ## 3. pytest + coverage floor (exit 5 = no tests collected = fail)
	FLASK_CONFIG=testing uv run pytest -q --cov=app --cov-report=term-missing:skip-covered \
		--cov-fail-under=$(COV_MIN)

gate-security:   ## 4. Security tests (auth inventory, CSRF, headers, cookies, prod config)
	FLASK_CONFIG=testing uv run pytest -q tests/security -p no:randomly \
		--junitxml=build/security-junit.xml
	@n=$$(grep -o 'tests="[0-9]*"' build/security-junit.xml | head -1 | grep -o '[0-9]*'); \
	if [ "$$n" -lt $(MIN_SECURITY_TESTS) ]; then \
		echo "Only $$n security tests ran (minimum $(MIN_SECURITY_TESTS))"; exit 1; fi; \
	echo "$$n security tests passed"

gate-sast:       ## 5. Bandit + Semgrep (free registry rules, metrics off)
	uv run bandit -q -r app scripts
	uv run semgrep scan $(SEMGREP_CONFIGS) --metrics=off --error --quiet app scripts

gate-audit:      ## 6. Dependency audit: runtime Python deps + npm dev deps
	@mkdir -p build
	uv export --no-dev --frozen --no-emit-project --no-header --format requirements-txt \
		-o build/requirements-runtime.txt
	uv run pip-audit --strict --disable-pip -r build/requirements-runtime.txt
	npm audit --audit-level=low

gate-web:        ## 7. Biome (JS) + html-validate on rendered pages
	npx biome ci --colors=off app/static/js tests/e2e playwright.config.js
	FLASK_CONFIG=testing uv run python scripts/render_pages.py
	npx html-validate build/html

gate-e2e:        ## 8. Playwright against gunicorn (production config) with seeded data
	./scripts/run_e2e.sh

gate-integrity:  ## 9. Anti-gaming: no edits to existing tests, skips, or gate config
	uv run python scripts/check_gate_integrity.py --base $(GATE_BASE)
