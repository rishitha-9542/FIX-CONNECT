"""
FIXCONNECT - Backend Configuration
Defines environment configs, database URIs, security tokens, and core business constants.
ZERO external API keys.
"""

import os
import secrets
import tempfile
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

# Ephemeral per-process fallback keys for local development/testing only.
# Production MUST supply strong secrets via environment variables.
_EPHEMERAL_SECRET_KEY = secrets.token_hex(32)
_EPHEMERAL_JWT_SECRET = secrets.token_hex(32)


def _parse_cors_origins(raw_value: str) -> list[str]:
    """Parses comma-separated CORS origins and strips insecure wildcards."""
    origins = [
        origin.strip()
        for origin in (raw_value or '').split(',')
        if origin.strip() and origin.strip() != '*'
    ]
    return origins or ['http://localhost:5000', 'http://127.0.0.1:5000']


class Config:
    # Security
    SECRET_KEY = os.getenv('SECRET_KEY') or _EPHEMERAL_SECRET_KEY
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY') or _EPHEMERAL_JWT_SECRET
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=int(os.getenv('JWT_EXPIRES_HOURS', '24')))
    ALLOW_TEST_HEADER_AUTH = False
    CORS_ORIGINS = _parse_cors_origins(
        os.getenv('CORS_ORIGINS', 'http://localhost:5000,http://127.0.0.1:5000')
    )
    UPLOAD_FOLDER = os.getenv('UPLOAD_FOLDER', os.path.join(BASE_DIR, 'instance', 'uploads'))
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = False  # Set to True in HTTPS production

    # Database Configuration (MySQL by default, with automatic SQLite fallback)
    MYSQL_USER = os.getenv('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', '')
    MYSQL_HOST = os.getenv('MYSQL_HOST', 'localhost')
    MYSQL_PORT = os.getenv('MYSQL_PORT', '3306')
    MYSQL_DB = os.getenv('MYSQL_DB', 'fixconnect_db')

    # Construct default MySQL URI
    DEFAULT_MYSQL_URI = f"mysql+mysqlconnector://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}"

    # Local fallback SQLite URI
    SQLITE_PATH = os.path.join(BASE_DIR, 'database', 'fixconnect.db')
    DEFAULT_SQLITE_URI = f"sqlite:///{SQLITE_PATH}"

    # Dynamic database URI resolution with automatic fallback
    @classmethod
    def resolve_db_uri(cls):
        if os.getenv('USE_SQLITE', '0') == '1':
            return cls.DEFAULT_SQLITE_URI
        try:
            import mysql.connector
            conn = mysql.connector.connect(
                user=cls.MYSQL_USER,
                password=cls.MYSQL_PASSWORD,
                host=cls.MYSQL_HOST,
                port=int(cls.MYSQL_PORT),
                connection_timeout=1
            )
            conn.close()
            return cls.DEFAULT_MYSQL_URI
        except Exception:
            return cls.DEFAULT_SQLITE_URI

    SQLALCHEMY_DATABASE_URI = None  # Will be set dynamically below
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Core Business Rules (STRICT CONSTANTS)
    BOOKING_FEE = 0.00                    # STRICT: ₹0 visit booking fee
    INSPECTION_FEE_DEFAULT = 199.00       # STRICT: ₹199 doorstep diagnostic visit fee
    WARRANTY_DAYS = 30                    # STRICT: 30-day service warranty for repeat problems

    # Reliability Governance Parameters
    RELIABILITY_BASELINE = 100
    RELIABILITY_WARNING_THRESHOLD = 80    # Score < 80 triggers automated warning
    RELIABILITY_REVIEW_THRESHOLD = 70     # Score < 70 alerts admin review
    RELIABILITY_SUSPENSION_THRESHOLD = 60 # Score < 60 triggers temporary suspension
    NO_SHOW_PENALTY_POINTS = 15           # Deduction per confirmed technician no-show
    LATE_ARRIVAL_PENALTY_POINTS = 3       # Deduction for unnotified late arrival
    POOR_REPAIR_PENALTY_POINTS = 10       # Deduction for confirmed poor repair complaint

    # Location & Search Defaults (Vijayawada Center)
    DEFAULT_LATITUDE = 16.5062
    DEFAULT_LONGITUDE = 80.6480
    DEFAULT_SEARCH_RADIUS_KM = 15.0


Config.SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL') or Config.resolve_db_uri()


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    TESTING = True
    DEBUG = True
    # Explicitly enabled only in isolated pytest runs for legacy header fixtures.
    ALLOW_TEST_HEADER_AUTH = True
    # In testing, use in-memory or dedicated test sqlite db
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    UPLOAD_FOLDER = os.path.join(tempfile.gettempdir(), 'fixconnect_test_uploads')
    WTF_CSRF_ENABLED = False


class ProductionConfig(Config):
    DEBUG = False
    ALLOW_TEST_HEADER_AUTH = False
    SESSION_COOKIE_SECURE = True

    @classmethod
    def validate_production_settings(cls):
        """Rejects missing or ephemeral secrets when running in production mode."""
        secret_key = os.getenv('SECRET_KEY', '').strip()
        jwt_secret = os.getenv('JWT_SECRET_KEY', '').strip()
        if not secret_key or len(secret_key) < 32:
            raise RuntimeError("ProductionConfig requires a strong SECRET_KEY (>=32 chars) environment variable.")
        if not jwt_secret or len(jwt_secret) < 32:
            raise RuntimeError("ProductionConfig requires a strong JWT_SECRET_KEY (>=32 chars) environment variable.")
        if '*' in os.getenv('CORS_ORIGINS', ''):
            raise RuntimeError("ProductionConfig disallows wildcard '*' in CORS_ORIGINS with credentials.")


config_by_name = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
