import os
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Config:
    ENV = os.getenv("FLASK_ENV", "development")
    DEBUG = ENV == "development"
    TESTING = False

    SECRET_KEY = os.getenv("SECRET_KEY", "sahidaam-dev-secret-change-in-prod")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "sahidaam-jwt-dev-secret-change-in-prod")
    JWT_ACCESS_EXPIRES = timedelta(hours=12)
    JWT_REFRESH_EXPIRES = timedelta(days=30)

    DEV_OTP_ECHO = os.getenv("DEV_OTP_ECHO", "true").lower() in ("1", "true", "yes")

    IS_VERCEL = bool(os.getenv("VERCEL"))

    # Defaults to SQLite for instant zero-config local dev; uses /tmp on Vercel serverless
    # (ephemeral unless DATABASE_URL points to managed PostgreSQL like Neon/Supabase).
    _default_db_path = Path("/tmp/sahidaam.db") if IS_VERCEL else (BASE_DIR / "sahidaam.db")
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{_default_db_path}",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    _default_upload_dir = "/tmp/sahidaam_uploads" if IS_VERCEL else str(BASE_DIR / "uploads")
    UPLOAD_FOLDER = Path(os.getenv("UPLOAD_FOLDER", _default_upload_dir)).resolve()
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH_MB", "12")) * 1024 * 1024
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "pdf"}

    CORS_ORIGINS = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173",
        ).split(",")
        if origin.strip()
    ]

    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()

    LIVE_PRICE_API_URL = os.getenv("LIVE_PRICE_API_URL", "").strip()
    LIVE_PRICE_API_KEY = os.getenv("LIVE_PRICE_API_KEY", "").strip()

    ROUNDING_TOLERANCE_INR = "1.00"
    RATE_REVIEW_THRESHOLD_PCT = "5.0"


class TestConfig(Config):
    TESTING = True
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    DEV_OTP_ECHO = True
