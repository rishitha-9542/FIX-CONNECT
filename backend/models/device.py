"""
FIXCONNECT - Device, Problem, Solution & Skill Models
Structured taxonomy for rule-based matching and future Phase 3 AI/ML integration.
"""

from datetime import datetime
from backend.extensions import db

# Junction table for technician skills
technician_skills = db.Table(
    'technician_skills',
    db.Column('technician_id', db.Integer, db.ForeignKey('technicians.id', ondelete='CASCADE'), primary_key=True),
    db.Column('skill_id', db.Integer, db.ForeignKey('skills.id', ondelete='CASCADE'), primary_key=True)
)


class Skill(db.Model):
    __tablename__ = 'skills'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    category = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)

    # Relationships
    technicians = db.relationship('Technician', secondary=technician_skills, backref=db.backref('skills', lazy='dynamic'))

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'category': self.category,
            'description': self.description
        }


class DeviceCategory(db.Model):
    __tablename__ = 'device_categories'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    slug = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    icon = db.Column(db.String(50), default='bi-gear', nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    devices = db.relationship('Device', backref='category', lazy='dynamic', cascade='all, delete-orphan')
    problems = db.relationship('Problem', backref='category', lazy='dynamic', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'slug': self.slug,
            'name': self.name,
            'icon': self.icon,
            'description': self.description
        }


class Device(db.Model):
    __tablename__ = 'devices'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    category_id = db.Column(db.Integer, db.ForeignKey('device_categories.id', ondelete='CASCADE'), nullable=False)
    brand = db.Column(db.String(100), nullable=False, index=True)
    model_name = db.Column(db.String(100), nullable=False)
    device_type = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'category_id': self.category_id,
            'brand': self.brand,
            'model_name': self.model_name,
            'device_type': self.device_type
        }


class ProblemCategory(db.Model):
    __tablename__ = 'problem_categories'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    category_id = db.Column(db.Integer, db.ForeignKey('device_categories.id', ondelete='CASCADE'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    severity = db.Column(db.Enum('LOW', 'MEDIUM', 'HIGH', 'CRITICAL', name='problem_severity'), default='MEDIUM', nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'category_id': self.category_id,
            'name': self.name,
            'severity': self.severity
        }


class Problem(db.Model):
    __tablename__ = 'problems'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    category_id = db.Column(db.Integer, db.ForeignKey('device_categories.id', ondelete='CASCADE'), nullable=False)
    symptom = db.Column(db.String(255), nullable=False, index=True)
    description = db.Column(db.Text)
    possible_causes = db.Column(db.Text, nullable=False)
    basic_checks = db.Column(db.Text, nullable=False)
    suggested_solution = db.Column(db.Text, nullable=False)
    severity = db.Column(db.Enum('LOW', 'MEDIUM', 'HIGH', 'CRITICAL', name='problem_severities'), default='MEDIUM', nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    solutions = db.relationship('Solution', backref='problem', lazy='dynamic', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'category_id': self.category_id,
            'category_name': self.category.name if self.category else None,
            'symptom': self.symptom,
            'description': self.description,
            'possible_causes': [c.strip() for c in self.possible_causes.split(';') if c.strip()],
            'basic_checks': [b.strip() for b in self.basic_checks.split(';') if b.strip()],
            'suggested_solution': self.suggested_solution,
            'severity': self.severity
        }


class Solution(db.Model):
    __tablename__ = 'solutions'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    problem_id = db.Column(db.Integer, db.ForeignKey('problems.id', ondelete='CASCADE'), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    diy_guide = db.Column(db.Text)
    estimated_parts_cost = db.Column(db.Numeric(10, 2), default=0.00)
    estimated_labor_cost = db.Column(db.Numeric(10, 2), default=0.00)
    requires_technician = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'problem_id': self.problem_id,
            'title': self.title,
            'diy_guide': self.diy_guide,
            'estimated_parts_cost': float(self.estimated_parts_cost) if self.estimated_parts_cost else 0.0,
            'estimated_labor_cost': float(self.estimated_labor_cost) if self.estimated_labor_cost else 0.0,
            'requires_technician': self.requires_technician
        }
