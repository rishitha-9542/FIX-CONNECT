"""
FIXCONNECT - Zone Expansion ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class PincodeFeasibilityLead(db.Model):
    __tablename__ = 'zxp_candidate_pincodes'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    pincode = db.Column(db.String(10), nullable=False, unique=True, index=True)
    city_name = db.Column(db.String(64), nullable=False, index=True)
    tier_class = db.Column(db.String(16), nullable=False, default='TIER_2')
    waitlist_signups = db.Column(db.Integer, nullable=False, default=0)
    verified_tech_supply = db.Column(db.Integer, nullable=False, default=0)
    feasibility_score = db.Column(db.Float, nullable=False, default=0.0)
    launch_stage = db.Column(db.String(24), nullable=False, default='SCOUTING', index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'pincode': self.pincode,
            'city_name': self.city_name,
            'tier_class': self.tier_class,
            'waitlist_signups': self.waitlist_signups,
            'verified_tech_supply': self.verified_tech_supply,
            'feasibility_score': round(float(self.feasibility_score), 1),
            'launch_stage': self.launch_stage,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class WaitlistDemandSignal(db.Model):
    __tablename__ = 'zxp_demand_probes'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    probe_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    pincode_id = db.Column(
        db.Integer,
        db.ForeignKey('zxp_candidate_pincodes.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    device_category = db.Column(db.String(48), nullable=False)
    monthly_est_volume = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'probe_ref': self.probe_ref,
            'pincode_id': self.pincode_id,
            'device_category': self.device_category,
            'monthly_est_volume': self.monthly_est_volume,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class ZoneLaunchBudget(db.Model):
    __tablename__ = 'zxp_launch_budgets'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    budget_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    pincode_id = db.Column(
        db.Integer,
        db.ForeignKey('zxp_candidate_pincodes.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    marketing_budget_inr = db.Column(db.Float, nullable=False)
    hub_setup_inr = db.Column(db.Float, nullable=False)
    projected_payback_months = db.Column(db.Integer, nullable=False, default=6)
    approved = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'budget_ref': self.budget_ref,
            'pincode_id': self.pincode_id,
            'marketing_budget_inr': round(float(self.marketing_budget_inr), 2),
            'hub_setup_inr': round(float(self.hub_setup_inr), 2),
            'projected_payback_months': self.projected_payback_months,
            'approved': bool(self.approved),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class ZoneGoLiveGate(db.Model):
    __tablename__ = 'zxp_readiness_gates'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    gate_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    pincode_id = db.Column(
        db.Integer,
        db.ForeignKey('zxp_candidate_pincodes.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    min_techs_met = db.Column(db.Boolean, nullable=False, default=False)
    spares_hub_linked = db.Column(db.Boolean, nullable=False, default=False)
    passed = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'gate_ref': self.gate_ref,
            'pincode_id': self.pincode_id,
            'min_techs_met': bool(self.min_techs_met),
            'spares_hub_linked': bool(self.spares_hub_linked),
            'passed': bool(self.passed),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
