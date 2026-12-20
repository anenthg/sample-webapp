# sample-webapp

A small Flask task tracker used to exercise the AI software factory harness.

## Quick start
```sh
cp .env.example .env          # then fill SECRET_KEY and SEED_PASSWORD
make setup db-up migrate seed
make run                      # http://127.0.0.1:5000  (user: demo@example.com)
make test
```

## Layout
- `app/` – `create_app()` factory; blueprints `auth`, `main`, `api`; `security.py` headers
- `app/templates/`, `app/static/js/` (ES modules, no bundler), `app/static/css/`
- `migrations/` – Alembic via Flask-Migrate
- `scripts/seed.py` – synthetic data only
- `docs/setup-notes.md` – tool versions and decisions
