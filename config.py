"""
LANWatch – configuration classes.
Values are loaded from environment variables (see .env.example).
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    # ── Security ──────────────────────────────────────────────────────────
    SECRET_KEY: str = os.environ.get("SECRET_KEY", "change-me-in-production")
    WTF_CSRF_ENABLED: bool = True

    # ── Database ──────────────────────────────────────────────────────────
    SQLALCHEMY_DATABASE_URI: str = os.environ.get(
        "DATABASE_URL",
        f"sqlite:///{BASE_DIR / 'instance' / 'lanwatch.db'}",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS: bool = False

    # ── Scanner ───────────────────────────────────────────────────────────
    SCAN_TIMEOUT: int = int(os.environ.get("SCAN_TIMEOUT", "3"))
    SCAN_RETRIES: int = int(os.environ.get("SCAN_RETRIES", "1"))
    # Minimum seconds between consecutive scans (rate-limit)
    SCAN_MIN_INTERVAL: int = int(os.environ.get("SCAN_MIN_INTERVAL", "30"))
    # Scheduler: auto-scan every N seconds (0 = disabled)
    SCAN_SCHEDULE_INTERVAL: int = int(os.environ.get("SCAN_SCHEDULE_INTERVAL", "0"))

    # ── Demo mode ─────────────────────────────────────────────────────────
    DEMO_MODE: bool = os.environ.get("LANWATCH_DEMO_MODE", "false").lower() == "true"

    # ── OUI / vendor lookup ───────────────────────────────────────────────
    OUI_CSV_PATH: str = str(BASE_DIR / "data" / "oui.csv")

    # ── Logging ───────────────────────────────────────────────────────────
    LOG_DIR: str = str(BASE_DIR / "logs")
    LOG_FILE: str = str(BASE_DIR / "logs" / "lanwatch.log")


class DevelopmentConfig(Config):
    DEBUG: bool = True


class ProductionConfig(Config):
    DEBUG: bool = False


config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
