"""Production configuration must be safe by default."""

import pytest

from app import create_app
from app.config import ConfigError, ProductionConfig


@pytest.fixture
def prod_app(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "x" * 64)
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@127.0.0.1:1/none")
    return create_app("production")


def test_production_has_debug_and_testing_off(prod_app):
    assert prod_app.debug is False
    assert prod_app.config["DEBUG"] is False
    assert prod_app.config["TESTING"] is False


def test_production_sets_request_limits(prod_app):
    assert prod_app.config["MAX_CONTENT_LENGTH"]
    assert prod_app.config["TRUSTED_HOSTS"]


def test_production_enables_hsts(prod_app):
    resp = prod_app.test_client().get("/healthz")
    assert "max-age=" in resp.headers["Strict-Transport-Security"]


def test_production_cookie_config(prod_app):
    cfg = prod_app.config
    assert cfg["SESSION_COOKIE_SECURE"] is True
    assert cfg["SESSION_COOKIE_HTTPONLY"] is True
    assert cfg["SESSION_COOKIE_SAMESITE"] in {"Lax", "Strict"}
    assert cfg["REMEMBER_COOKIE_SECURE"] is True


def test_default_config_is_production(monkeypatch):
    monkeypatch.delenv("FLASK_CONFIG", raising=False)
    monkeypatch.setenv("SECRET_KEY", "x" * 64)
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@127.0.0.1:1/none")
    monkeypatch.setattr("app.load_dotenv", lambda: None)
    assert create_app().config["ENABLE_HSTS"] is True


@pytest.mark.parametrize("missing", ["SECRET_KEY", "DATABASE_URL"])
def test_refuses_to_start_without_required_env(monkeypatch, missing):
    monkeypatch.setenv("SECRET_KEY", "x" * 64)
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@127.0.0.1:1/none")
    monkeypatch.setenv(missing, "")
    with pytest.raises(ConfigError):
        ProductionConfig()


def test_csrf_is_enabled_in_production(prod_app):
    assert prod_app.config["WTF_CSRF_ENABLED"] is True
    assert "csrf" in prod_app.extensions
