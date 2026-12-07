"""
FIXCONNECT - Technician Rewards ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class RewardMilestoneTier(db.Model):
    __tablename__ = 'trw_milestone_tiers'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    tier_code = db.Column(db.String(32), nullable=False, unique=True, index=True)
    title = db.Column(db.String(80), nullable=False)
    min_monthly_jobs = db.Column(db.Integer, nullable=False, default=20)
    min_avg_rating = db.Column(db.Float, nullable=False, default=4.5)
    max_rework_rate_pct = db.Column(db.Float, nullable=False, default=3.0)
    bonus_inr = db.Column(db.Float, nullable=False, default=1500.0)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'tier_code': self.tier_code,
            'title': self.title,
            'min_monthly_jobs': self.min_monthly_jobs,
            'min_avg_rating': round(float(self.min_avg_rating), 2),
            'max_rework_rate_pct': round(float(self.max_rework_rate_pct), 2),
            'bonus_inr': round(float(self.bonus_inr), 2),
            'is_active': bool(self.is_active),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class TechnicianBadgeAward(db.Model):
    __tablename__ = 'trw_technician_badges'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    award_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    badge_code = db.Column(db.String(40), nullable=False)
    badge_label = db.Column(db.String(80), nullable=False)
    points_awarded = db.Column(db.Integer, nullable=False, default=100)
    awarded_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'award_ref': self.award_ref,
            'technician_id': self.technician_id,
            'badge_code': self.badge_code,
            'badge_label': self.badge_label,
            'points_awarded': self.points_awarded,
            'awarded_at': self.awarded_at.isoformat() if self.awarded_at else None,
        }


class MilestoneBonusPayout(db.Model):
    __tablename__ = 'trw_bonus_payouts'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    payout_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    tier_id = db.Column(
        db.Integer,
        db.ForeignKey('trw_milestone_tiers.id', ondelete='RESTRICT'),
        nullable=False,
    )
    month_tag = db.Column(db.String(7), nullable=False, index=True)
    bonus_inr = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(24), nullable=False, default='ELIGIBLE', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'payout_ref': self.payout_ref,
            'technician_id': self.technician_id,
            'tier_id': self.tier_id,
            'month_tag': self.month_tag,
            'bonus_inr': round(float(self.bonus_inr), 2),
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class TechnicianStreakRecord(db.Model):
    __tablename__ = 'trw_streak_snapshots'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    streak_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    technician_id = db.Column(db.Integer, nullable=False, index=True)
    month_tag = db.Column(db.String(7), nullable=False, index=True)
    completed_jobs = db.Column(db.Integer, nullable=False)
    avg_rating = db.Column(db.Float, nullable=False)
    rework_rate_pct = db.Column(db.Float, nullable=False)
    streak_days = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'streak_ref': self.streak_ref,
            'technician_id': self.technician_id,
            'month_tag': self.month_tag,
            'completed_jobs': self.completed_jobs,
            'avg_rating': round(float(self.avg_rating), 2),
            'rework_rate_pct': round(float(self.rework_rate_pct), 2),
            'streak_days': self.streak_days,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
