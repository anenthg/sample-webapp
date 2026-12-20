# Setup notes

What is installed, which version, and why. Updated every phase.

## Phase 1 (2026-12-20)

### Runtime
| Tool | Version | Why |
|---|---|---|
| uv | 0.10.9 (already installed) | Python env + lockfile (`uv.lock`) |
| Python | 3.13.12 (uv-managed, `.python-version`) | 3.15 is too new for some wheels; 3.13 is the conservative pin |
| Postgres | `postgres:18-alpine` via `compose.yaml`, bound to `127.0.0.1:5434` | Matches the research recommendation (Postgres in CI). Port 5434 because 5433 is used by another local project |
| Docker | 29.1.3 / Compose v2.40.3 (already installed) | Runs the local DB only |

### Python dependencies (pinned exactly in `pyproject.toml`; versions checked on PyPI 2026-12-20)
| Package | Version | Note |
|---|---|---|
| Flask | 3.1.3 | `TRUSTED_HOSTS` config (added in 3.1) is used |
| Flask-SQLAlchemy | 3.1.1 | Latest; last release 2023 but works with SQLAlchemy 2.1 (tests pass) |
| SQLAlchemy | 2.1.10 | |
| Flask-Migrate | 4.1.0 | Alembic 1.20.1 pulled transitively |
| Flask-WTF | 1.3.0 | CSRFProtect app-wide (forms + JSON API via `X-CSRFToken`) |
| WTForms | 3.3.2 (transitive) | Uses `SelectChoice` (tuple choices deprecated in 3.3, removed in 3.4) |
| Flask-Login | 0.6.3 | Latest; session auth |
| email-validator | 2.4.0 | Required by WTForms `Email()` |
| psycopg[binary] | 3.3.10 | Postgres driver (`postgresql+psycopg://`) |
| python-dotenv | 1.2.4 | Loads `.env` locally; `.env` is gitignored |
| gunicorn | 27.0.1 | Production-style server for Playwright in CI (Phase 2) |
| pytest (dev) | 9.2.0 | |

### Decisions
- **No Flask-Talisman.** Last release 1.1.0 in Aug 2023. Security headers are a short
  `after_request` hook in `app/security.py`, asserted by tests.
- **Default config is `production`.** `FLASK_CONFIG` must be set to `development` explicitly;
  debug is off in every config (use `flask run --debug` deliberately if needed).
- **`SECRET_KEY` and `DATABASE_URL` have no code fallbacks.** The app refuses to start without them.
- **Secure cookies even locally.** Verified in Chrome that `Secure` session cookies work over
  `http://127.0.0.1` (it is a secure context), so no dev override was needed.
- **Two models.** `User` (required by login) + `Task` (the domain model).
