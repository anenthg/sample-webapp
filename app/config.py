"""Environment-driven configuration.

SECRET_KEY and DATABASE_URL come from the environment only. There are no
fallback secrets in code: the app refuses to start without them.
"""

import os


class ConfigError(RuntimeError):
    """Raised when required configuration is missing."""


def _require_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise ConfigError(f"{name} must be set in the environment (see .env.example)")
    return value


class BaseConfig:
    DEBUG = False
    TESTING = False

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Cookies: secure by default everywhere.
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_SECURE = True
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"

    # Request hardening.
    MAX_CONTENT_LENGTH = 1 * 1024 * 1024  # 1 MiB

    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600

    ENABLE_HSTS = False

    def __init__(self) -> None:
        self.SECRET_KEY = _require_env("SECRET_KEY")
        self.SQLALCHEMY_DATABASE_URI = _require_env("DATABASE_URL")
        self.TRUSTED_HOSTS: list[str] = ["127.0.0.1", "localhost"]


class DevelopmentConfig(BaseConfig):
    # Debug stays off even in development; use `flask run --debug` explicitly
    # if you want the reloader and debugger on your own machine.
    pass


class TestingConfig(BaseConfig):
    TESTING = True

    def __init__(self) -> None:
        self.SECRET_KEY = _require_env("SECRET_KEY")
        self.SQLALCHEMY_DATABASE_URI = _require_env("TEST_DATABASE_URL")
        self.TRUSTED_HOSTS: list[str] = ["127.0.0.1", "localhost"]


class ProductionConfig(BaseConfig):
    ENABLE_HSTS = True

    def __init__(self) -> None:
        super().__init__()
        hosts = os.environ.get("TRUSTED_HOSTS", "").strip()
        if hosts:
            self.TRUSTED_HOSTS = [h.strip() for h in hosts.split(",") if h.strip()]


CONFIGS: dict[str, type[BaseConfig]] = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
