"""
app/__init__.py – Flask application factory.
"""
import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path

from flask import Flask

from config import config_by_name


def create_app(config_name: str = "default") -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__, instance_relative_config=True)

    # ── Load config ──────────────────────────────────────────────────────
    app.config.from_object(config_by_name[config_name])

    # Ensure instance folder exists (SQLite DB lives here)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    # Ensure log directory exists
    Path(app.config["LOG_DIR"]).mkdir(parents=True, exist_ok=True)

    # ── Set up logging ───────────────────────────────────────────────────
    _configure_logging(app)

    # ── Initialize extensions ────────────────────────────────────────────
    from app.extensions import csrf, db, login_manager

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to access LANWatch."
    login_manager.login_message_category = "warning"

    # ── Register blueprints ──────────────────────────────────────────────
    from app.auth.routes import auth_bp
    from app.dashboard.routes import dashboard_bp
    from app.devices.routes import devices_bp
    from app.scanner.routes import scanner_bp
    from app.alerts.routes import alerts_bp
    from app.scans.routes import scans_bp
    from app.reports.routes import reports_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(devices_bp)
    app.register_blueprint(scanner_bp)
    app.register_blueprint(alerts_bp)
    app.register_blueprint(scans_bp)
    app.register_blueprint(reports_bp)

    # ── Create DB tables ─────────────────────────────────────────────────
    with app.app_context():
        from app.extensions import db as _db  # noqa: F811
        _db.create_all()
        app.logger.info("Database tables verified/created.")

    # ── Start background scheduler ───────────────────────────────────────
    with app.app_context():
        from app.scanner.scheduler import start_scheduler
        start_scheduler(app)

    # ── Inject globals into templates ────────────────────────────────────
    _register_template_globals(app)

    app.logger.info(
        "LANWatch started. Demo mode: %s", app.config.get("DEMO_MODE")
    )
    return app


def _configure_logging(app: Flask) -> None:
    """Configure rotating file logger + console logger."""
    log_level = logging.DEBUG if app.config.get("DEBUG") else logging.INFO
    formatter = logging.Formatter(
        "[%(asctime)s] %(levelname)s %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # File handler
    fh = RotatingFileHandler(
        app.config["LOG_FILE"], maxBytes=5 * 1024 * 1024, backupCount=3
    )
    fh.setLevel(log_level)
    fh.setFormatter(formatter)

    # Console handler
    ch = logging.StreamHandler()
    ch.setLevel(log_level)
    ch.setFormatter(formatter)

    app.logger.setLevel(log_level)
    app.logger.addHandler(fh)
    app.logger.addHandler(ch)


def _register_template_globals(app: Flask) -> None:
    """Inject variables available in every template."""

    @app.context_processor
    def inject_globals():  # type: ignore[return]
        from app.alerts.service import unread_alert_count
        from flask_login import current_user

        count = 0
        if current_user.is_authenticated:
            try:
                count = unread_alert_count()
            except Exception:
                count = 0
        return {
            "demo_mode": app.config.get("DEMO_MODE", False),
            "unread_alert_count": count,
        }
