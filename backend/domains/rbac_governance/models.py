"""
FIXCONNECT - Fine-Grained RBAC Matrix & Maker-Checker Governance ORM Models
Tables prefixed with `rg_` for role permission matrix rules, user scoped grants,
dual-approval maker-checker requests, and tamper-evident sensitive access audits.
"""

from datetime import datetime, timezone
import hashlib
import json

from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


ROLE_NAMES = (
    'CUSTOMER',
    'TECHNICIAN',
    'ADMIN',
    'OPS_ADMIN',
    'FINANCE_ADMIN',
    'AUDITOR',
    'SUPER_ADMIN',
)

EFFECTS = ('ALLOW', 'DENY')

RISK_TIERS = ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')

ELEVATION_MODES = (
    'PERMANENT',
    'TIME_BOUNDED',
    'EMERGENCY_BREAKGLASS',
)

MC_ACTION_TYPES = (
    'GRANT_ELEVATION',
    'REVOKE_GRANT',
    'MATRIX_RULE_UPSERT',
    'MATRIX_RULE_DELETE',
    'SENSITIVE_OPERATION',
)

MC_STATUSES = (
    'PENDING',
    'PARTIALLY_APPROVED',
    'APPROVED',
    'REJECTED',
    'EXPIRED',
    'CANCELLED',
    'EXECUTED',
)

AUDIT_DECISIONS = (
    'ALLOWED',
    'DENIED',
    'CHALLENGE_REQUIRED',
    'EXECUTED',
    'REVOKED',
)

GENESIS_AUDIT_HASH = 'RG_GENESIS_000000000000000000000000000000000000000000000000000000'


class RolePermissionMatrix(db.Model):
    __tablename__ = 'rg_role_permissions'
    __table_args__ = (
        db.UniqueConstraint(
            'role_name',
            'permission_key',
            'resource_scope',
            name='uq_rg_role_perm_scope',
        ),
    )

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    rule_ref = db.Column(db.String(64), unique=True, nullable=False, index=True)
    role_name = db.Column(
        db.Enum(*ROLE_NAMES, name='rg_role_names'),
        nullable=False,
        index=True,
    )
    permission_key = db.Column(db.String(120), nullable=False, index=True)
    resource_scope = db.Column(db.String(80), nullable=False, default='GLOBAL', index=True)
    effect = db.Column(
        db.Enum(*EFFECTS, name='rg_effects'),
        nullable=False,
        default='ALLOW',
    )
    risk_tier = db.Column(
        db.Enum(*RISK_TIERS, name='rg_risk_tiers'),
        nullable=False,
        default='LOW',
        index=True,
    )
    requires_maker_checker = db.Column(db.Boolean, nullable=False, default=False)
    min_checker_quorum = db.Column(db.Integer, nullable=False, default=1)
    description = db.Column(db.String(255), nullable=True)
    active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_by_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'rule_ref': self.rule_ref,
            'role_name': self.role_name,
            'permission_key': self.permission_key,
            'resource_scope': self.resource_scope,
            'effect': self.effect,
            'risk_tier': self.risk_tier,
            'requires_maker_checker': bool(self.requires_maker_checker),
            'min_checker_quorum': int(self.min_checker_quorum or 1),
            'description': self.description,
            'active': bool(self.active),
            'created_by_user_id': self.created_by_user_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class MakerCheckerRequest(db.Model):
    __tablename__ = 'rg_maker_checker_requests'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    request_ref = db.Column(db.String(64), unique=True, nullable=False, index=True)
    action_type = db.Column(
        db.Enum(*MC_ACTION_TYPES, name='rg_mc_action_types'),
        nullable=False,
        index=True,
    )
    permission_key = db.Column(db.String(120), nullable=False, index=True)
    resource_scope = db.Column(db.String(80), nullable=False, default='GLOBAL')
    risk_tier = db.Column(
        db.Enum(*RISK_TIERS, name='rg_mc_risk_tiers'),
        nullable=False,
        default='HIGH',
        index=True,
    )
    target_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    maker_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    checker_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    required_quorum = db.Column(db.Integer, nullable=False, default=1)
    approvals_count = db.Column(db.Integer, nullable=False, default=0)
    approver_ids_json = db.Column(db.Text, nullable=False, default='[]')
    payload_json = db.Column(db.Text, nullable=False, default='{}')
    justification = db.Column(db.String(500), nullable=False)
    status = db.Column(
        db.Enum(*MC_STATUSES, name='rg_mc_statuses'),
        nullable=False,
        default='PENDING',
        index=True,
    )
    decision_notes = db.Column(db.String(500), nullable=True)
    sla_deadline_at = db.Column(db.DateTime, nullable=False, index=True)
    decided_at = db.Column(db.DateTime, nullable=True)
    executed_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False, index=True)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)

    def to_dict(self) -> dict:
        try:
            approver_ids = json.loads(self.approver_ids_json or '[]')
        except (TypeError, ValueError):
            approver_ids = []
        try:
            payload = json.loads(self.payload_json or '{}')
        except (TypeError, ValueError):
            payload = {}

        now = _utcnow()
        sla_breached = (
            self.status in ('PENDING', 'PARTIALLY_APPROVED')
            and self.sla_deadline_at is not None
            and self.sla_deadline_at < now
        )
        return {
            'id': self.id,
            'request_ref': self.request_ref,
            'action_type': self.action_type,
            'permission_key': self.permission_key,
            'resource_scope': self.resource_scope,
            'risk_tier': self.risk_tier,
            'target_user_id': self.target_user_id,
            'maker_user_id': self.maker_user_id,
            'checker_user_id': self.checker_user_id,
            'required_quorum': int(self.required_quorum or 1),
            'approvals_count': int(self.approvals_count or 0),
            'approver_ids': approver_ids,
            'payload': payload,
            'justification': self.justification,
            'status': self.status,
            'decision_notes': self.decision_notes,
            'sla_deadline_at': self.sla_deadline_at.isoformat() if self.sla_deadline_at else None,
            'sla_breached': sla_breached,
            'decided_at': self.decided_at.isoformat() if self.decided_at else None,
            'executed_at': self.executed_at.isoformat() if self.executed_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class UserScopedGrant(db.Model):
    __tablename__ = 'rg_user_grants'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    grant_ref = db.Column(db.String(64), unique=True, nullable=False, index=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    permission_key = db.Column(db.String(120), nullable=False, index=True)
    resource_scope = db.Column(db.String(80), nullable=False, default='GLOBAL', index=True)
    effect = db.Column(
        db.Enum(*EFFECTS, name='rg_grant_effects'),
        nullable=False,
        default='ALLOW',
    )
    elevation_mode = db.Column(
        db.Enum(*ELEVATION_MODES, name='rg_elevation_modes'),
        nullable=False,
        default='PERMANENT',
    )
    reason = db.Column(db.String(255), nullable=False)
    granted_by_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    maker_checker_request_id = db.Column(
        db.Integer,
        db.ForeignKey('rg_maker_checker_requests.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    starts_at = db.Column(db.DateTime, default=_utcnow, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=True, index=True)
    revoked = db.Column(db.Boolean, nullable=False, default=False, index=True)
    revoked_at = db.Column(db.DateTime, nullable=True)
    revoked_by_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
    )
    revoke_reason = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False)

    target_user = db.relationship('User', foreign_keys=[user_id], lazy='joined')

    def is_currently_active(self, at_time: datetime | None = None) -> bool:
        now = at_time or _utcnow()
        if self.revoked:
            return False
        if self.starts_at and self.starts_at > now:
            return False
        if self.expires_at and self.expires_at <= now:
            return False
        return True

    def to_dict(self) -> dict:
        now = _utcnow()
        is_expired = bool(self.expires_at and self.expires_at <= now)
        user_dict = self.target_user.to_dict() if self.target_user else {}
        return {
            'id': self.id,
            'grant_ref': self.grant_ref,
            'user_id': self.user_id,
            'user_email': user_dict.get('email'),
            'user_role': user_dict.get('role'),
            'permission_key': self.permission_key,
            'resource_scope': self.resource_scope,
            'effect': self.effect,
            'elevation_mode': self.elevation_mode,
            'reason': self.reason,
            'granted_by_user_id': self.granted_by_user_id,
            'maker_checker_request_id': self.maker_checker_request_id,
            'starts_at': self.starts_at.isoformat() if self.starts_at else None,
            'expires_at': self.expires_at.isoformat() if self.expires_at else None,
            'revoked': bool(self.revoked),
            'is_expired': is_expired,
            'is_active': self.is_currently_active(now),
            'revoked_at': self.revoked_at.isoformat() if self.revoked_at else None,
            'revoked_by_user_id': self.revoked_by_user_id,
            'revoke_reason': self.revoke_reason,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class SensitiveAccessAudit(db.Model):
    __tablename__ = 'rg_sensitive_audits'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    audit_ref = db.Column(db.String(64), unique=True, nullable=False, index=True)
    actor_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    actor_role = db.Column(db.String(40), nullable=False, default='UNKNOWN')
    target_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id', ondelete='SET NULL'),
        nullable=True,
        index=True,
    )
    permission_key = db.Column(db.String(120), nullable=False, index=True)
    resource_scope = db.Column(db.String(80), nullable=False, default='GLOBAL')
    decision = db.Column(
        db.Enum(*AUDIT_DECISIONS, name='rg_audit_decisions'),
        nullable=False,
        index=True,
    )
    risk_tier = db.Column(
        db.Enum(*RISK_TIERS, name='rg_audit_risk_tiers'),
        nullable=False,
        default='LOW',
        index=True,
    )
    reason_code = db.Column(db.String(80), nullable=False, index=True)
    context_json = db.Column(db.Text, nullable=False, default='{}')
    prev_hash = db.Column(db.String(64), nullable=False)
    record_hash = db.Column(db.String(64), nullable=False, index=True)
    ip_address = db.Column(db.String(64), nullable=True)
    created_at = db.Column(db.DateTime, default=_utcnow, nullable=False, index=True)

    def compute_digest(self) -> str:
        payload = {
            'audit_ref': self.audit_ref,
            'actor_user_id': self.actor_user_id,
            'actor_role': self.actor_role,
            'target_user_id': self.target_user_id,
            'permission_key': self.permission_key,
            'resource_scope': self.resource_scope,
            'decision': self.decision,
            'risk_tier': self.risk_tier,
            'reason_code': self.reason_code,
            'context_json': self.context_json or '{}',
            'prev_hash': self.prev_hash,
            'created_at': self.created_at.isoformat() if self.created_at else '',
        }
        canonical = json.dumps(payload, sort_keys=True, separators=(',', ':'))
        return hashlib.sha256(canonical.encode('utf-8')).hexdigest()

    def to_dict(self) -> dict:
        try:
            context = json.loads(self.context_json or '{}')
        except (TypeError, ValueError):
            context = {}
        return {
            'id': self.id,
            'audit_ref': self.audit_ref,
            'actor_user_id': self.actor_user_id,
            'actor_role': self.actor_role,
            'target_user_id': self.target_user_id,
            'permission_key': self.permission_key,
            'resource_scope': self.resource_scope,
            'decision': self.decision,
            'risk_tier': self.risk_tier,
            'reason_code': self.reason_code,
            'context': context,
            'prev_hash': self.prev_hash,
            'record_hash': self.record_hash,
            'ip_address': self.ip_address,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
