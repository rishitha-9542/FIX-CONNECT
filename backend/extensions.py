"""
FIXCONNECT - Extensions & Shared Plugins
Initializes SQLAlchemy ORM, CORS, and password hashing.
ZERO external API dependencies.
"""

from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash

# Initialize extensions
db = SQLAlchemy()
cors = CORS()


class PasswordHasher:
    """Wrapper for secure password hashing and verification."""

    @staticmethod
    def hash_password(plain_password: str) -> str:
        """Hashes a plain-text password using werkzeug PBKDF2/SHA256."""
        if not plain_password:
            raise ValueError("Password cannot be empty")
        return generate_password_hash(plain_password)

    @staticmethod
    def verify_password(plain_password: str, password_hash: str) -> bool:
        """Verifies a plain-text password against the stored secure hash."""
        if not plain_password or not password_hash:
            return False
        return check_password_hash(password_hash, plain_password)


password_hasher = PasswordHasher()
