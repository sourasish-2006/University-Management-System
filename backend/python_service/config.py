"""Environment-based configuration for UniversityOS Flask backend."""

import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
DEFAULT_DB_DIR = BASE_DIR / "database"


def _normalize_database_url(url: str) -> str:
    """Convert deprecated postgres:// scheme to postgresql:// for SQLAlchemy 2.x."""
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql://", 1)
    return url


def _default_sqlite_uri() -> str:
    if os.environ.get("VERCEL") == "1":
        return "sqlite:////tmp/ums.db"
    try:
        DEFAULT_DB_DIR.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{DEFAULT_DB_DIR / 'ums.db'}"
    except OSError:
        return "sqlite:////tmp/ums.db"


def _parse_cors_origins(raw: str | None) -> list[str]:
    if not raw:
        return [
            "http://localhost:5000",
            "http://127.0.0.1:5000",
            "http://localhost:5500",
            "http://127.0.0.1:5500",
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "http://localhost:8000",
            "http://127.0.0.1:8000",
        ]
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


# Generated once per process if unset in local development/testing.
_EPHEMERAL_SECRET = secrets.token_urlsafe(48)


class BaseConfig:
    APP_NAME = "UniversityOS"
    API_VERSION = "2.0.0"
    DEBUG = False
    TESTING = False

    SECRET_KEY = os.environ.get("SECRET_KEY") or _EPHEMERAL_SECRET
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY") or SECRET_KEY
    JWT_ALGORITHM = "HS256"
    PASSWORD_HASH_METHOD = os.environ.get("PASSWORD_HASH_METHOD", "pbkdf2:sha256:600000")
    JWT_ACCESS_TOKEN_MINUTES = int(os.environ.get("JWT_ACCESS_TOKEN_MINUTES", "60"))
    PASSWORD_RESET_TOKEN_MINUTES = int(os.environ.get("PASSWORD_RESET_TOKEN_MINUTES", "30"))
    ALLOW_DEV_PASSWORD_RESET_TOKEN = (
        os.environ.get("ALLOW_DEV_PASSWORD_RESET_TOKEN", "false").lower() == "true"
    )

    _env_db_url = os.environ.get("DATABASE_URL")
    SQLALCHEMY_DATABASE_URI = (
        _normalize_database_url(_env_db_url) if _env_db_url else _default_sqlite_uri()
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    CORS_ORIGINS = _parse_cors_origins(os.environ.get("CORS_ORIGINS"))

    RATELIMIT_ENABLED = True
    RATELIMIT_DEFAULT = os.environ.get("RATELIMIT_DEFAULT", "200 per hour")
    RATELIMIT_STORAGE_URI = os.environ.get("RATELIMIT_STORAGE_URI", "memory://")
    RATELIMIT_HEADERS_ENABLED = True

    MAX_CONTENT_LENGTH = 1 * 1024 * 1024  # 1 MB JSON request body guard
    JSON_SORT_KEYS = False
    AUTO_CREATE_TABLES = os.environ.get("AUTO_CREATE_TABLES", "false").lower() == "true"


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    AUTO_CREATE_TABLES = os.environ.get("AUTO_CREATE_TABLES", "true").lower() == "true"


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    PASSWORD_HASH_METHOD = "pbkdf2:sha256:10000"
    SECRET_KEY = "test-secret-key-not-for-production-use-only"
    JWT_SECRET_KEY = "test-jwt-secret-key-not-for-production-use-only"
    RATELIMIT_ENABLED = False
    AUTO_CREATE_TABLES = True
    ALLOW_DEV_PASSWORD_RESET_TOKEN = True
    CORS_ORIGINS = ["http://localhost:5000"]


class ProductionConfig(BaseConfig):
    DEBUG = False
    TESTING = False
    AUTO_CREATE_TABLES = os.environ.get("AUTO_CREATE_TABLES", "false").lower() == "true"

    @classmethod
    def validate(cls) -> None:
        secret = os.environ.get("SECRET_KEY")
        jwt_secret = os.environ.get("JWT_SECRET_KEY") or secret
        if not secret or len(secret) < 32:
            raise RuntimeError(
                "Production requires SECRET_KEY environment variable with at least 32 characters."
            )
        if not jwt_secret or len(jwt_secret) < 32:
            raise RuntimeError(
                "Production requires JWT_SECRET_KEY (or SECRET_KEY) with at least 32 characters."
            )
        if "*" in cls.CORS_ORIGINS:
            raise RuntimeError("Production CORS_ORIGINS must not contain wildcard '*'.")


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config(env_name: str | None = None):
    resolved = (
        env_name
        or os.environ.get("APP_ENV")
        or os.environ.get("FLASK_ENV")
        or ("production" if os.environ.get("VERCEL") == "1" else "development")
    ).lower()
    return CONFIG_MAP.get(resolved, DevelopmentConfig)
