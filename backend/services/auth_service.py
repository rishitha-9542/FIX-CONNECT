"""
FIXCONNECT - Authentication Service
Handles customer, technician, and admin authentication, profile management, and password hashing.
"""

from datetime import datetime, timedelta, timezone
import jwt
from flask import current_app
from backend.config import Config
from backend.extensions import db, password_hasher
from backend.models import User, Customer, Technician, Admin, Reliability, Skill
from backend.validators.input_validators import validate_email, validate_phone, validate_password_strength


class AuthService:

    @staticmethod
    def _get_jwt_secret() -> str:
        try:
            return current_app.config.get('JWT_SECRET_KEY') or Config.JWT_SECRET_KEY
        except RuntimeError:
            return Config.JWT_SECRET_KEY

    @classmethod
    def generate_access_token(cls, user: User) -> str:
        """Generates a signed HS256 JWT access token for an authenticated user."""
        now = datetime.now(timezone.utc)
        try:
            exp_delta = current_app.config.get('JWT_ACCESS_TOKEN_EXPIRES', timedelta(hours=24))
        except RuntimeError:
            exp_delta = timedelta(hours=24)

        payload = {
            'sub': str(user.id),
            'role': user.role,
            'email': user.email,
            'iat': now,
            'exp': now + exp_delta,
        }
        return jwt.encode(payload, cls._get_jwt_secret(), algorithm='HS256')

    @classmethod
    def verify_access_token(cls, token: str) -> dict | None:
        """Verifies a Bearer JWT token and returns decoded claims, or None if invalid."""
        if not token:
            return None
        try:
            return jwt.decode(token, cls._get_jwt_secret(), algorithms=['HS256'])
        except jwt.PyJWTError:
            return None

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

    @staticmethod
    def authenticate_user(email: str, password: str, expected_role: str = None) -> tuple[bool, dict | str]:
        """Authenticates user with email and secure password hash verification."""
        email = email.strip().lower() if email else ''
        if not email or not password:
            return False, "Email and password are required"

        user = User.query.filter_by(email=email).first()
        if not user:
            return False, "Invalid email or password"

        if user.status != 'ACTIVE':
            return False, f"Account is {user.status.lower()}. Please contact support."

        is_valid_pwd = password_hasher.verify_password(password, user.password_hash)
        if not is_valid_pwd:
            return False, "Invalid email or password"

        if expected_role and user.role != expected_role:
            return False, f"Unauthorized portal access for role '{user.role}'"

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
            'access_token': AuthService.generate_access_token(user),
        }

    @staticmethod
    def change_password(user_id: int, old_password: str, new_password: str) -> tuple[bool, str]:
        """Changes password after verifying old password."""
        user = User.query.get(user_id)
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
