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

## Phase 2 (2026-12-20): deterministic gates

### Supply-chain cooldown
- `[tool.uv] exclude-newer = "7 days"` in `pyproject.toml`: uv ignores releases newer than 7 days.
- `.npmrc`: `min-release-age=7` (supported by npm 11.17; documented in npm's config docs) plus
  `save-exact=true`.
- Gate tool versions below are the newest releases that were at least 7 days old on 2026-12-20.
- GitHub Actions are pinned to full commit SHAs of releases at least 7 days old.

### Python gate tools (dev dependency group)
| Tool | Version | Gate |
|---|---|---|
| ruff | 0.17.7 | 1: lint + format |
| ty | 1.4.0 | 2: type check |
| pytest-cov | 7.1.0 | 3: coverage floor (80%, set in Makefile) |
| bandit | 1.9.4 | 5 |
| semgrep | 1.189.0 | 5: registry rulesets p/python, p/flask, p/javascript; `--metrics=off` |
| pip-audit | 2.10.1 | 6: audits *runtime* deps only (`uv export --no-dev`) |

### Node dev tools (`package.json`, dev only)
| Tool | Version | Gate |
|---|---|---|
| @biomejs/biome | 2.6.11 | 7: JS lint + format |
| html-validate | 11.29.0 | 7: validates rendered pages from `scripts/render_pages.py` |
| @playwright/test | 1.66.0 | 8: e2e (Chromium headless shell in `~/Library/Caches/ms-playwright`) |
| @axe-core/playwright | 4.14.1 | 8: accessibility assertions on key pages |

### GitHub Actions (SHA-pinned)
| Action | Tag | SHA |
|---|---|---|
| actions/checkout | v7.0.1 | 3d3c42e5aac5ba805825da76410c181273ba90b1 |
| astral-sh/setup-uv | v10.4.2 | 36300bab3f61b84e19f32b6bd26b7897f3c7e951 |
| actions/setup-node | v7.2.0 | 8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce |
| actions/upload-artifact | v7.0.2 | cf430e030ddbb5b0abf93d22962f4752f3646cd9 |

### Decisions
- **ty over Pyrefly.** Both passed the codebase (Pyrefly 1.5.3: 0 errors). ty is from the same
  vendor as uv and Ruff, keeps its config in `pyproject.toml`, and caught a planted model type
  error. Flask-SQLAlchemy's dynamic `db.Model` needs a `TYPE_CHECKING` alias to the static
  `DeclarativeBase` in `app/models.py`.
- **Biome over ESLint.** One pinned binary for lint and format, no plugin tree to audit.
- **Security tests are inventory-driven.** `tests/security/test_route_auth.py` walks
  `app.url_map`, so any route an agent adds is checked automatically. The public allowlist lives
  in `tests/security/conftest.py` (code-owned).
- **E2E uses the production config** under gunicorn on 127.0.0.1:5001, with its own database
  (`webapp_e2e`), throwaway `SECRET_KEY`/`SEED_PASSWORD` per run, and video, traces and
  screenshots for every test. The shared fixture fails any test with a console error, CSP
  violation, page error, 5xx, or failed script/stylesheet/image load.
- **Anti-gaming (gate 9)** also blocks new `conftest.py` files, new files in `tests/security/`,
  `pragma: no cover`, `# nosec` and `nosemgrep`. New test files elsewhere under `tests/` are
  allowed (TDD needs them). Override needs the `gate-override` label, honoured only when the
  label event's actor is in `OVERRIDE_ACTORS` (so a bot cannot self-approve).
- **CI runs every gate even after a failure** (`if: !cancelled()`), so one run reports all
  problems. Locally, `make check` stops at the first failure.
- **Deferred:** mutation testing (mutmut) as a nightly job; Lighthouse CI; `tsc --checkJs`
  over the JSDoc types.
