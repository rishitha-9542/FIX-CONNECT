"""
FIXCONNECT - B2B Contract SLAs ORM Models
"""

from datetime import datetime, timezone
from backend.extensions import db


class B2bSlaContractPolicy(db.Model):
    __tablename__ = 'bcs_contract_policies'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    policy_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    account_name = db.Column(db.String(100), nullable=False)
    monthly_retainer_inr = db.Column(db.Float, nullable=False)
    response_sla_mins = db.Column(db.Integer, nullable=False, default=120)
    uptime_target_pct = db.Column(db.Float, nullable=False, default=98.0)
    penalty_pct_per_point = db.Column(db.Float, nullable=False, default=2.5)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    def to_dict(self):
        return {
            'id': self.id,
            'policy_code': self.policy_code,
            'account_name': self.account_name,
            'monthly_retainer_inr': round(float(self.monthly_retainer_inr), 2),
            'response_sla_mins': self.response_sla_mins,
            'uptime_target_pct': round(float(self.uptime_target_pct), 2),
            'penalty_pct_per_point': round(float(self.penalty_pct_per_point), 2),
            'is_active': bool(self.is_active),
        }


class B2bMonthlySlaScorecard(db.Model):
    __tablename__ = 'bcs_monthly_scorecards'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    scorecard_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    policy_id = db.Column(
        db.Integer,
        db.ForeignKey('bcs_contract_policies.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    month_tag = db.Column(db.String(7), nullable=False, index=True)
    total_tickets = db.Column(db.Integer, nullable=False)
    breached_tickets = db.Column(db.Integer, nullable=False)
    achieved_uptime_pct = db.Column(db.Float, nullable=False)
    sla_status = db.Column(db.String(20), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'scorecard_ref': self.scorecard_ref,
            'policy_id': self.policy_id,
            'month_tag': self.month_tag,
            'total_tickets': self.total_tickets,
            'breached_tickets': self.breached_tickets,
            'achieved_uptime_pct': round(float(self.achieved_uptime_pct), 2),
            'sla_status': self.sla_status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class B2bSlaCreditNote(db.Model):
    __tablename__ = 'bcs_sla_credit_notes'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    credit_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    scorecard_id = db.Column(
        db.Integer,
        db.ForeignKey('bcs_monthly_scorecards.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    credit_amount_inr = db.Column(db.Float, nullable=False)
    applied_to_invoice = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'credit_ref': self.credit_ref,
            'scorecard_id': self.scorecard_id,
            'credit_amount_inr': round(float(self.credit_amount_inr), 2),
            'applied_to_invoice': bool(self.applied_to_invoice),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class B2bSlaBreachTicket(db.Model):
    __tablename__ = 'bcs_breach_incidents'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    incident_ref = db.Column(db.String(48), nullable=False, unique=True, index=True)
    policy_id = db.Column(
        db.Integer,
        db.ForeignKey('bcs_contract_policies.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    booking_id = db.Column(db.Integer, nullable=False, index=True)
    delay_minutes = db.Column(db.Integer, nullable=False)
    root_cause = db.Column(db.String(160), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'incident_ref': self.incident_ref,
            'policy_id': self.policy_id,
            'booking_id': self.booking_id,
            'delay_minutes': self.delay_minutes,
            'root_cause': self.root_cause,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
