"""
FIXCONNECT - Authentication Service
Handles customer, technician, and admin authentication, profile management, and password hashing.
"""

from datetime import datetime, timedelta, timezone
import hashlib
import secrets
import time
import uuid
import jwt
from flask import current_app, has_app_context
from backend.config import Config
from backend.extensions import db, password_hasher
from backend.models import User, Customer, Technician, Admin, Reliability, Skill, PasswordResetToken, RevokedToken
from backend.services.audit_service import AuditService, AuditCategory, AuditSeverity
from backend.validators.input_validators import validate_email, validate_phone, validate_password_strength


class AuthService:

    MAX_FAILED_LOGIN_ATTEMPTS = 5
    LOCKOUT_WINDOW_SECONDS = 300
    RESET_TOKEN_TTL_MINUTES = 15
    _login_failures: dict[str, list[float]] = {}

    @staticmethod
    def _hash_reset_token(raw_token: str) -> str:
        return hashlib.sha256(raw_token.encode('utf-8')).hexdigest()

    @classmethod
    def clear_rate_limits(cls) -> None:
        cls._login_failures.clear()

    @classmethod
    def _rate_limit_key(cls, email: str, ip_address: str) -> str:
        return f"{(email or '').strip().lower()}|{ip_address or '127.0.0.1'}"

    @classmethod
    def is_login_rate_limited(cls, email: str, ip_address: str = '127.0.0.1') -> bool:
        key = cls._rate_limit_key(email, ip_address)
        now = time.time()
        attempts = [t for t in cls._login_failures.get(key, []) if now - t < cls.LOCKOUT_WINDOW_SECONDS]
        if attempts:
            cls._login_failures[key] = attempts
        else:
            cls._login_failures.pop(key, None)
        return len(attempts) >= cls.MAX_FAILED_LOGIN_ATTEMPTS

    @classmethod
    def _record_failed_attempt(cls, email: str, ip_address: str) -> None:
        key = cls._rate_limit_key(email, ip_address)
        now = time.time()
        attempts = [t for t in cls._login_failures.get(key, []) if now - t < cls.LOCKOUT_WINDOW_SECONDS]
        attempts.append(now)
        cls._login_failures[key] = attempts

    @staticmethod
    def _get_jwt_secret() -> str:
        try:
            return current_app.config.get('JWT_SECRET_KEY') or Config.JWT_SECRET_KEY
        except RuntimeError:
            return Config.JWT_SECRET_KEY

    @classmethod
    def generate_access_token(cls, user: User) -> str:
        """Generates a signed HS256 JWT access token with unique jti for revocation."""
        now = datetime.now(timezone.utc)
        try:
            exp_delta = current_app.config.get('JWT_ACCESS_TOKEN_EXPIRES', timedelta(hours=24))
        except RuntimeError:
            exp_delta = timedelta(hours=24)

        payload = {
            'sub': str(user.id),
            'role': user.role,
            'email': user.email,
            'jti': uuid.uuid4().hex,
            'iat': now,
            'exp': now + exp_delta,
        }
        return jwt.encode(payload, cls._get_jwt_secret(), algorithm='HS256')

    @classmethod
    def verify_access_token(cls, token: str) -> dict | None:
        """Verifies a Bearer JWT token and checks revocation status."""
        if not token:
            return None
        try:
            claims = jwt.decode(token, cls._get_jwt_secret(), algorithms=['HS256'])
        except jwt.PyJWTError:
            return None

        jti = claims.get('jti')
        if jti and has_app_context():
            try:
                if RevokedToken.query.filter_by(jti=jti).first():
                    return None
            except Exception:
                pass
        return claims

    @classmethod
    def revoke_access_token(cls, token: str) -> bool:
        """Records a JWT's jti in revoked_tokens so logged-out tokens are rejected."""
        claims = cls.verify_access_token(token)
        if not claims or not claims.get('jti'):
            return False
        jti = claims['jti']
        if not has_app_context():
            return False
        if RevokedToken.query.filter_by(jti=jti).first():
            return True
        exp_ts = claims.get('exp')
        exp_dt = datetime.fromtimestamp(exp_ts, tz=timezone.utc) if isinstance(exp_ts, (int, float)) else None
        user_id = int(claims['sub']) if str(claims.get('sub', '')).isdigit() else None
        db.session.add(RevokedToken(jti=jti, user_id=user_id, expires_at=exp_dt))
        db.session.commit()
        return True

    @staticmethod
    def register_customer(data: dict) -> tuple[bool, dict | str]:
        """Registers a new customer with all profile details."""
        email = data.get('email', '').strip().lower()
        password = data.get('password', '')
        name = data.get('name', '').strip()
        phone = data.get('phone', '').strip()

        # Validations
        if not validate_email(email):
            return False, "Invalid email address format"
        is_pwd_ok, pwd_msg = validate_password_strength(password)
        if not is_pwd_ok:
            return False, pwd_msg
        if not validate_phone(phone):
            return False, "Invalid phone number format"
        if not name:
            return False, "Full name is required"

        # Check existing user
        if User.query.filter_by(email=email).first():
            return False, "A user with this email address already exists"
        if User.query.filter_by(phone=phone).first():
            return False, "A user with this phone number already exists"

        # Create user & customer
        password_hash = password_hasher.hash_password(password)
        user = User(
            email=email,
            password_hash=password_hash,
            role='CUSTOMER',
            phone=phone,
            status='ACTIVE'
        )
        db.session.add(user)
        db.session.flush()

        customer = Customer(
            user_id=user.id,
            name=name,
            address=data.get('address', 'Benz Circle, Vijayawada'),
            area=data.get('area', 'Benz Circle'),
            city=data.get('city', 'Vijayawada'),
            district=data.get('district', 'Krishna'),
            state=data.get('state', 'Andhra Pradesh'),
            pincode=data.get('pincode', '520010'),
            latitude=data.get('latitude', 16.5062),
            longitude=data.get('longitude', 80.6480)
        )
        db.session.add(customer)
        db.session.commit()

        cust_dict = customer.to_dict()
        return True, {
            'user': user.to_dict(),
            'customer': cust_dict,
            'profile': cust_dict,
            'access_token': AuthService.generate_access_token(user),
        }

    @staticmethod
    def register_technician(data: dict) -> tuple[bool, dict | str]:
        """Registers a new technician partner."""
        email = data.get('email', '').strip().lower()
        password = data.get('password', '')
        name = data.get('name', '').strip()
        phone = data.get('phone', '').strip()

        if not validate_email(email):
            return False, "Invalid email address format"
        is_pwd_ok, pwd_msg = validate_password_strength(password)
        if not is_pwd_ok:
            return False, pwd_msg
        if not validate_phone(phone):
            return False, "Invalid phone number format"
        if not name:
            return False, "Full name is required"

        if User.query.filter_by(email=email).first():
            return False, "A user with this email address already exists"
        if User.query.filter_by(phone=phone).first():
            return False, "A user with this phone number already exists"

        password_hash = password_hasher.hash_password(password)
        user = User(
            email=email,
            password_hash=password_hash,
            role='TECHNICIAN',
            phone=phone,
            status='ACTIVE'
        )
        db.session.add(user)
        db.session.flush()

        technician = Technician(
            user_id=user.id,
            name=name,
            specialty=data.get('specialty', 'Electronics Specialist'),
            experience_years=int(data.get('experience_years', 1)),
            rating=5.00,
            reliability_score=95,
            inspection_fee=199.00,
            base_area=data.get('base_area') or data.get('base_location') or 'Governorpet',
            city=data.get('city', 'Vijayawada'),
            latitude=data.get('latitude', 16.5135),
            longitude=data.get('longitude', 80.6275),
            is_verified=False,
            status='ACTIVE',
            availability='AVAILABLE'
        )
        db.session.add(technician)
        db.session.flush()

        # Create initial reliability record
        reliability = Reliability(
            technician_id=technician.id,
            rating=5.00,
            completed_jobs=0,
            no_shows=0,
            cancellations=0,
            response_rate=100.0,
            on_time_rate=100.0,
            reliability_score=95,
            warning_count=0,
            is_suspended=False
        )
        db.session.add(reliability)

        # Attach skills if provided
        skill_names = data.get('skills', [])
        if skill_names and isinstance(skill_names, list):
            for sname in skill_names:
                sk = Skill.query.filter_by(name=sname).first()
                if sk:
                    technician.skills.append(sk)

        db.session.commit()

        tech_dict = technician.to_dict()
        return True, {
            'user': user.to_dict(),
            'technician': tech_dict,
            'profile': tech_dict,
            'access_token': AuthService.generate_access_token(user),
        }

    @classmethod
    def authenticate_user(
        cls,
        email: str,
        password: str,
        expected_role: str = None,
        ip_address: str = '127.0.0.1'
    ) -> tuple[bool, dict | str]:
        """Authenticates user with strict password hash verification and brute-force lockout."""
        email = email.strip().lower() if email else ''
        if not email or not password:
            return False, "Email and password are required"

        if cls.is_login_rate_limited(email, ip_address):
            AuditService.log_event(
                action="USER_LOGIN_RATE_LIMITED",
                category=AuditCategory.AUTHENTICATION,
                resource_type="USER_ACCOUNT",
                user_email=email,
                ip_address=ip_address,
                severity=AuditSeverity.WARNING,
            )
            return False, "Too many failed login attempts. Please try again in 5 minutes."

        user = User.query.filter_by(email=email).first()
        if not user:
            cls._record_failed_attempt(email, ip_address)
            AuditService.log_event(
                action="USER_LOGIN_FAILED",
                category=AuditCategory.AUTHENTICATION,
                resource_type="USER_ACCOUNT",
                user_email=email,
                ip_address=ip_address,
                severity=AuditSeverity.WARNING,
            )
            return False, "Invalid email or password"

        if user.status != 'ACTIVE':
            return False, f"Account is {user.status.lower()}. Please contact support."

        is_valid_pwd = password_hasher.verify_password(password, user.password_hash)
        if not is_valid_pwd:
            cls._record_failed_attempt(email, ip_address)
            AuditService.log_event(
                action="USER_LOGIN_FAILED",
                category=AuditCategory.AUTHENTICATION,
                resource_type="USER_ACCOUNT",
                user_id=user.id,
                user_email=user.email,
                user_role=user.role,
                ip_address=ip_address,
                severity=AuditSeverity.WARNING,
            )
            return False, "Invalid email or password"

        if expected_role and user.role != expected_role:
            return False, f"Unauthorized portal access for role '{user.role}'"

        # Clear failed attempts on successful login
        cls._login_failures.pop(cls._rate_limit_key(email, ip_address), None)

        # Build user payload
        profile = None
        if user.role == 'CUSTOMER' and user.customer_profile:
            profile = user.customer_profile.to_dict()
        elif user.role == 'TECHNICIAN' and user.technician_profile:
            profile = user.technician_profile.to_dict()
        elif user.role == 'ADMIN' and user.admin_profile:
            profile = user.admin_profile.to_dict()

        return True, {
            'user': user.to_dict(),
            'profile': profile,
            'access_token': cls.generate_access_token(user),
        }

    @staticmethod
    def change_password(user_id: int, old_password: str, new_password: str) -> tuple[bool, str]:
        """Changes password after verifying old password."""
        user = db.session.get(User, user_id)
        if not user:
            return False, "User not found"

        if not password_hasher.verify_password(old_password, user.password_hash):
            return False, "Current password is incorrect"

        is_ok, msg = validate_password_strength(new_password)
        if not is_ok:
            return False, msg

        user.password_hash = password_hasher.hash_password(new_password)
        db.session.commit()
        return True, "Password updated successfully"

    @classmethod
    def request_password_reset(cls, identifier: str) -> tuple[bool, dict]:
        """
        Generates a single-use SHA-256 hashed password reset token for a matching email or phone.
        Always returns a non-enumerating success payload.
        """
        raw_ident = (identifier or '').strip()
        payload: dict[str, str] = {
            'message': 'If an account matches those details, a password reset token has been generated.'
        }
        if not raw_ident:
            return True, payload

        user = (
            User.query.filter_by(email=raw_ident.lower()).first()
            or User.query.filter_by(phone=raw_ident).first()
        )
        if not user or user.status != 'ACTIVE':
            return True, payload

        now = datetime.now(timezone.utc)
        # Invalidate any prior unused reset tokens for this user
        PasswordResetToken.query.filter(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None)
        ).update({'used_at': now})

        raw_token = f"FC-{secrets.token_urlsafe(24)}"
        token_row = PasswordResetToken(
            user_id=user.id,
            token_hash=cls._hash_reset_token(raw_token),
            expires_at=now + timedelta(minutes=cls.RESET_TOKEN_TTL_MINUTES),
        )
        db.session.add(token_row)
        db.session.commit()

        try:
            from backend.services.notification_service import NotificationService
            NotificationService.send_notification(
                user_id=user.id,
                title="Password Reset Requested",
                message="A password reset was requested for your FixConnect account (expires in 15 minutes).",
                notification_type="SECURITY_ALERT",
                link_url="/auth/reset-password.html"
            )
        except Exception:
            pass

        AuditService.log_event(
            action="PASSWORD_RESET_REQUESTED",
            category=AuditCategory.AUTHENTICATION,
            resource_type="USER_ACCOUNT",
            resource_id=str(user.id),
            user_id=user.id,
            user_email=user.email,
            user_role=user.role,
            severity=AuditSeverity.NOTICE,
        )

        # Expose reset_token only during isolated testing / local debug
        if has_app_context() and (current_app.config.get('TESTING') or current_app.config.get('DEBUG')):
            payload['reset_token'] = raw_token
        return True, payload

    @classmethod
    def verify_reset_token(cls, raw_token: str) -> tuple[bool, str]:
        """Validates whether a password reset token exists, is unused, and has not expired."""
        token_clean = (raw_token or '').strip()
        if not token_clean:
            return False, "Reset token is required"
        row = PasswordResetToken.query.filter_by(token_hash=cls._hash_reset_token(token_clean)).first()
        if not row or not row.is_valid():
            return False, "Invalid or expired reset token"
        return True, "Reset token is valid"

    @classmethod
    def reset_password(cls, raw_token: str, new_password: str) -> tuple[bool, str]:
        """Validates reset token and updates the user's password."""
        token_clean = (raw_token or '').strip()
        if not token_clean:
            return False, "Reset token is required"

        row = PasswordResetToken.query.filter_by(token_hash=cls._hash_reset_token(token_clean)).first()
        if not row or not row.is_valid():
            return False, "Invalid or expired reset token"

        is_ok, msg = validate_password_strength(new_password)
        if not is_ok:
            return False, msg

        user = db.session.get(User, row.user_id)
        if not user or user.status != 'ACTIVE':
            return False, "Account unavailable for password reset"

        user.password_hash = password_hasher.hash_password(new_password)
        row.used_at = datetime.now(timezone.utc)
        db.session.commit()

        AuditService.log_event(
            action="PASSWORD_RESET_COMPLETED",
            category=AuditCategory.AUTHENTICATION,
            resource_type="USER_ACCOUNT",
            resource_id=str(user.id),
            user_id=user.id,
            user_email=user.email,
            user_role=user.role,
            severity=AuditSeverity.NOTICE,
        )
        return True, "Password reset successfully. You may now sign in."
