import os

from dotenv import load_dotenv
from flask import Flask, jsonify, redirect, render_template, request, url_for
from flask_wtf.csrf import CSRFError

from app.config import CONFIGS
from app.extensions import csrf, db, login_manager, migrate
from app.security import init_security_headers


def create_app(config_name: str | None = None) -> Flask:
    load_dotenv()
    name = config_name or os.environ.get("FLASK_CONFIG", "production")
    if name not in CONFIGS:
        raise ValueError(f"Unknown config {name!r}; expected one of {sorted(CONFIGS)}")

    app = Flask(__name__)
    app.config.from_object(CONFIGS[name]())

    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.session_protection = "strong"

    from app import models  # noqa: F401  (register models for migrations)
    from app.api import bp as api_bp
    from app.auth import bp as auth_bp
    from app.main import bp as main_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(api_bp, url_prefix="/api")

    init_security_headers(app)

    @login_manager.user_loader
    def load_user(user_id: str) -> models.User | None:
        return db.session.get(models.User, int(user_id))

    @login_manager.unauthorized_handler
    def unauthorized():  # type: ignore[no-untyped-def]
        if request.blueprint == "api":
            return jsonify(error="authentication required"), 401
        return redirect(url_for("auth.login", next=request.path))

    @app.errorhandler(CSRFError)
    def csrf_error(err: CSRFError):  # type: ignore[no-untyped-def]
        if request.blueprint == "api":
            return jsonify(error="CSRF token missing or invalid"), 400
        return render_template("error.html", message="Your form expired. Please try again."), 400

    @app.get("/healthz")
    def healthz():  # type: ignore[no-untyped-def]
        return jsonify(status="ok")

    return app
