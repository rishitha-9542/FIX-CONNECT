"""
FIXCONNECT - User & Role Models
Implements User, Customer, Technician, Admin, and TechnicianVerification.
"""

from datetime import datetime
from backend.extensions import db


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    email = db.Column(db.String(191), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum('CUSTOMER', 'TECHNICIAN', 'ADMIN', name='user_roles'), nullable=False, default='CUSTOMER', index=True)
    phone = db.Column(db.String(20), unique=True, nullable=False)
    status = db.Column(db.Enum('ACTIVE', 'SUSPENDED', 'BLOCKED', name='user_statuses'), nullable=False, default='ACTIVE', index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    customer_profile = db.relationship('Customer', backref='user', uselist=False, cascade='all, delete-orphan')
    technician_profile = db.relationship('Technician', backref='user', uselist=False, cascade='all, delete-orphan')
    admin_profile = db.relationship('Admin', backref='user', uselist=False, cascade='all, delete-orphan')
    notifications = db.relationship('Notification', backref='user', lazy='dynamic', cascade='all, delete-orphan')

    def to_dict(self):
        name = None
        if self.role == 'CUSTOMER' and self.customer_profile:
            name = self.customer_profile.name
        elif self.role == 'TECHNICIAN' and self.technician_profile:
            name = self.technician_profile.name
        elif self.role == 'ADMIN' and self.admin_profile:
            name = self.admin_profile.name

        return {
            'id': self.id,
            'name': name,
            'email': self.email,
            'role': self.role,
            'phone': self.phone,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Customer(db.Model):
    __tablename__ = 'customers'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    address = db.Column(db.Text, nullable=False)
    area = db.Column(db.String(100), nullable=False)
    city = db.Column(db.String(100), default='Vijayawada', nullable=False)
    district = db.Column(db.String(100), default='Krishna', nullable=False)
    state = db.Column(db.String(100), default='Andhra Pradesh', nullable=False)
    pincode = db.Column(db.String(10), nullable=False, index=True)
    latitude = db.Column(db.Numeric(10, 8), default=16.5062, nullable=False)
    longitude = db.Column(db.Numeric(11, 8), default=80.6480, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    bookings = db.relationship('Booking', backref='customer', lazy='dynamic')
    reviews = db.relationship('Review', backref='customer', lazy='dynamic')
    complaints = db.relationship('Complaint', backref='customer', lazy='dynamic')

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'email': self.user.email if self.user else None,
            'phone': self.user.phone if self.user else None,
            'name': self.name,
            'address': self.address,
            'area': self.area,
            'city': self.city,
            'district': self.district,
            'state': self.state,
            'pincode': self.pincode,
            'latitude': float(self.latitude) if self.latitude is not None else 16.5062,
            'longitude': float(self.longitude) if self.longitude is not None else 80.6480,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Technician(db.Model):
    __tablename__ = 'technicians'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    specialty = db.Column(db.String(150), default='Electronics Specialist', nullable=False)
    experience_years = db.Column(db.Integer, default=1, nullable=False)
    rating = db.Column(db.Numeric(3, 2), default=5.00, nullable=False, index=True)
    reviews_count = db.Column(db.Integer, default=0, nullable=False)
    completed_jobs = db.Column(db.Integer, default=0, nullable=False)
    response_rate = db.Column(db.Numeric(5, 2), default=100.00, nullable=False)
    on_time_rate = db.Column(db.Numeric(5, 2), default=100.00, nullable=False)
    no_shows = db.Column(db.Integer, default=0, nullable=False)
    reliability_score = db.Column(db.Integer, default=95, nullable=False, index=True)
    inspection_fee = db.Column(db.Numeric(10, 2), default=199.00, nullable=False)
    is_verified = db.Column(db.Boolean, default=False, nullable=False)
    availability = db.Column(db.Enum('AVAILABLE', 'BUSY', 'OFFLINE', name='tech_availability'), default='AVAILABLE', nullable=False, index=True)
    status = db.Column(db.Enum('ACTIVE', 'UNDER_REVIEW', 'SUSPENDED', 'BLOCKED', name='tech_status'), default='ACTIVE', nullable=False, index=True)
    base_area = db.Column(db.String(100), default='Governorpet', nullable=False)
    city = db.Column(db.String(100), default='Vijayawada', nullable=False)
    latitude = db.Column(db.Numeric(10, 8), default=16.5135, nullable=False)
    longitude = db.Column(db.Numeric(11, 8), default=80.6275, nullable=False)
    avatar_url = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    service_areas = db.relationship('ServiceArea', backref='technician', lazy='dynamic', cascade='all, delete-orphan')
    verifications = db.relationship('TechnicianVerification', backref='technician', lazy='dynamic', cascade='all, delete-orphan')
    bookings = db.relationship('Booking', backref='technician', lazy='dynamic')
    reviews = db.relationship('Review', backref='technician', lazy='dynamic')
    reliability_record = db.relationship('Reliability', backref='technician', uselist=False, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'name': self.name,
            'email': self.user.email if self.user else None,
            'phone': self.user.phone if self.user else None,
            'specialty': self.specialty,
            'experience_years': self.experience_years,
            'rating': float(self.rating) if self.rating is not None else 5.0,
            'reviews_count': self.reviews_count,
            'completed_jobs': self.completed_jobs,
            'response_rate': float(self.response_rate) if self.response_rate is not None else 100.0,
            'on_time_rate': float(self.on_time_rate) if self.on_time_rate is not None else 100.0,
            'no_shows': self.no_shows,
            'reliability_score': self.reliability_score,
            'inspection_fee': float(self.inspection_fee) if self.inspection_fee is not None else 199.00,
            'is_verified': self.is_verified,
            'availability': self.availability,
            'status': self.status,
            'base_area': self.base_area,
            'city': self.city,
            'latitude': float(self.latitude) if self.latitude is not None else 16.5135,
            'longitude': float(self.longitude) if self.longitude is not None else 80.6275,
            'avatar_url': self.avatar_url or 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150&auto=format&fit=crop&q=80',
            'skills': [s.name for s in self.skills] if hasattr(self, 'skills') else []
        }


class Admin(db.Model):
    __tablename__ = 'admins'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    designation = db.Column(db.String(100), default='Platform Administrator', nullable=False)
    permissions_level = db.Column(db.Enum('SUPER_ADMIN', 'OPERATIONS', 'SUPPORT', name='admin_perms'), default='OPERATIONS', nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'name': self.name,
            'email': self.user.email if self.user else None,
            'phone': self.user.phone if self.user else None,
            'designation': self.designation,
            'permissions_level': self.permissions_level
        }


class TechnicianVerification(db.Model):
    __tablename__ = 'technician_verifications'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    technician_id = db.Column(db.Integer, db.ForeignKey('technicians.id', ondelete='CASCADE'), nullable=False)
    id_type = db.Column(db.Enum('AADHAAR', 'PAN', 'VOTER_ID', 'DRIVING_LICENSE', name='id_types'), nullable=False)
    id_number = db.Column(db.String(100), nullable=False)
    document_path = db.Column(db.String(255))
    certificate_path = db.Column(db.String(255))
    status = db.Column(db.Enum('PENDING', 'VERIFIED', 'REJECTED', name='verification_statuses'), default='PENDING', nullable=False)
    rejection_reason = db.Column(db.Text)
    verified_by = db.Column(db.Integer, db.ForeignKey('admins.id', ondelete='SET NULL'))
    verified_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    notes = db.Column(db.Text)

    def to_dict(self):
        return {
            'id': self.id,
            'technician_id': self.technician_id,
            'id_type': self.id_type,
            'id_number': self.id_number,
            'status': self.status,
            'document_path': self.document_path,
            'certificate_path': self.certificate_path,
            'verified_at': self.verified_at.isoformat() if self.verified_at else None,
            'notes': self.notes
        }
