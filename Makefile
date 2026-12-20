.PHONY: setup db-up db-down migrate seed run test

setup:            ## Install Python deps from the lockfile
	uv sync --frozen

db-up:            ## Start local Postgres (127.0.0.1:5434)
	docker compose up -d --wait db

db-down:
	docker compose down

migrate:          ## Apply database migrations
	uv run flask --app app db upgrade

seed:             ## Create the demo user and synthetic tasks
	uv run python scripts/seed.py

run:              ## Run the dev server on 127.0.0.1 only
	uv run flask --app app run --host 127.0.0.1 --port 5000

test:
	uv run pytest
