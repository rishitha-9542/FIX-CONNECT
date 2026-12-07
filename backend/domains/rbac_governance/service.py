"""
FIXCONNECT - Fine-Grained RBAC Matrix & Maker-Checker Governance Service
Orchestrates permission catalog CRUD, user scoped & time-bounded grants,
effective capability evaluation, dual-approval workflows, and tamper-evident audits.
"""

from datetime import datetime, timedelta, timezone
import json
import uuid

from backend.extensions import db
from backend.models import User
from backend.domains.rbac_governance.models import (
    AUDIT_DECISIONS,
    EFFECTS,
    GENESIS_AUDIT_HASH,
    MC_STATUSES,
    MakerCheckerRequest,
    RISK_TIERS,
    ROLE_NAMES,
    RolePermissionMatrix,
    SensitiveAccessAudit,
    UserScopedGrant,
)
from backend.domains.rbac_governance.policy_engine import (
    check_quorum,
    classify_action_risk,
    evaluate_policy_diff,
    resolve_effective_permission,
)
from backend.domains.rbac_governance.validators import (
    RbacConflictError,
    RbacForbiddenError,
    RbacNotFoundError,
    RbacValidationError,
    parse_int,
    prevent_duplicate_checker,
    prevent_self_approval,
    validate_enum,
    validate_evaluate_payload,
    validate_maker_checker_create_payload,
    validate_maker_checker_decision_payload,
    validate_matrix_rule_payload,
    validate_permission_key,
    validate_resource_scope,
    validate_user_grant_payload,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _require_user(user_id: int, label: str = 'User') -> User:
    user = db.session.get(User, user_id)
    if not user:
        raise RbacNotFoundError(f"{label} #{user_id} not found.")
    return user


def _record_sensitive_audit(
    actor_user_id: int | None,
    actor_role: str,
    target_user_id: int | None,
    permission_key: str,
    resource_scope: str,
    decision: str,
    risk_tier: str,
    reason_code: str,
    context: dict | None = None,
    ip_address: str | None = None,
) -> SensitiveAccessAudit:
    last_entry = SensitiveAccessAudit.query.order_by(SensitiveAccessAudit.id.desc()).first()
    prev_hash = last_entry.record_hash if last_entry else GENESIS_AUDIT_HASH

    now = _utcnow()
    audit = SensitiveAccessAudit(
        audit_ref=f"AUD-{now.strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6].upper()}",
        actor_user_id=actor_user_id,
        actor_role=(actor_role or 'UNKNOWN').upper()[:40],
        target_user_id=target_user_id,
        permission_key=permission_key,
        resource_scope=resource_scope,
        decision=decision,
        risk_tier=risk_tier,
        reason_code=reason_code[:80],
        context_json=json.dumps(context or {}, sort_keys=True),
        prev_hash=prev_hash,
        record_hash='',
        ip_address=(ip_address or '')[:64] or None,
        created_at=now,
    )
    audit.record_hash = audit.compute_digest()
    db.session.add(audit)
    return audit


class RbacGovernanceService:
    """Service layer for RBAC permission matrix, scoped grants, maker-checker, and audits."""

    # ------------------------------------------------------------------
    # Role Permission Matrix Catalog CRUD & Diff
    # ------------------------------------------------------------------
    @staticmethod
    def list_matrix_rules(
        role_name: str | None = None,
        permission_key: str | None = None,
        risk_tier: str | None = None,
        active_only: bool = False,
    ) -> list[dict]:
        query = RolePermissionMatrix.query
        if role_name:
            norm_role = validate_enum(role_name, ROLE_NAMES, 'role_name')
            query = query.filter(RolePermissionMatrix.role_name == norm_role)
        if permission_key:
            query = query.filter(RolePermissionMatrix.permission_key.ilike(f"%{permission_key.strip()}%"))
        if risk_tier:
            norm_risk = validate_enum(risk_tier, RISK_TIERS, 'risk_tier')
            query = query.filter(RolePermissionMatrix.risk_tier == norm_risk)
        if active_only:
            query = query.filter(RolePermissionMatrix.active.is_(True))

        rows = query.order_by(
            RolePermissionMatrix.role_name.asc(),
            RolePermissionMatrix.permission_key.asc(),
            RolePermissionMatrix.resource_scope.asc(),
        ).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def create_or_upsert_matrix_rule(
        payload: dict,
        actor_user_id: int | None = None,
        ip_address: str | None = None,
    ) -> dict:
        data = validate_matrix_rule_payload(payload, partial=False)
        risk_info = classify_action_risk(data['permission_key'], explicit_risk_tier=data.get('risk_tier'))

        risk_tier = risk_info['risk_tier']
        requires_mc = data.get('requires_maker_checker')
        if requires_mc is None:
            requires_mc = risk_info['requires_maker_checker']
        quorum = data.get('min_checker_quorum')
        if quorum is None:
            quorum = risk_info['recommended_quorum'] if requires_mc else 1

        existing = RolePermissionMatrix.query.filter_by(
            role_name=data['role_name'],
            permission_key=data['permission_key'],
            resource_scope=data['resource_scope'],
        ).first()

        if existing and not data.get('upsert', False):
            raise RbacConflictError(
                f"Matrix rule already exists for {data['role_name']} / {data['permission_key']} / {data['resource_scope']}."
            )

        if data.get('rule_ref'):
            ref_owner = RolePermissionMatrix.query.filter_by(rule_ref=data['rule_ref']).first()
            if ref_owner and (not existing or ref_owner.id != existing.id):
                raise RbacConflictError(f"rule_ref '{data['rule_ref']}' is already in use.")

        if existing:
            if data.get('rule_ref'):
                existing.rule_ref = data['rule_ref']
            existing.effect = data['effect']
            existing.risk_tier = risk_tier
            existing.requires_maker_checker = bool(requires_mc)
            existing.min_checker_quorum = int(quorum)
            if 'description' in data:
                existing.description = data['description']
            if 'active' in data:
                existing.active = data['active']
            existing.updated_at = _utcnow()
            rule = existing
            action = 'updated'
        else:
            ref = data.get('rule_ref') or (
                f"RMX-{data['role_name'][:4]}-{uuid.uuid4().hex[:6].upper()}"
            )
            rule = RolePermissionMatrix(
                rule_ref=ref,
                role_name=data['role_name'],
                permission_key=data['permission_key'],
                resource_scope=data['resource_scope'],
                effect=data['effect'],
                risk_tier=risk_tier,
                requires_maker_checker=bool(requires_mc),
                min_checker_quorum=int(quorum),
                description=data.get('description'),
                active=data.get('active', True),
                created_by_user_id=actor_user_id,
            )
            db.session.add(rule)
            action = 'created'

        db.session.flush()
        _record_sensitive_audit(
            actor_user_id=actor_user_id,
            actor_role='ADMIN',
            target_user_id=None,
            permission_key=rule.permission_key,
            resource_scope=rule.resource_scope,
            decision='EXECUTED',
            risk_tier=rule.risk_tier,
            reason_code=f"MATRIX_RULE_{action.upper()}",
            context={'rule_ref': rule.rule_ref, 'role_name': rule.role_name, 'effect': rule.effect},
            ip_address=ip_address,
        )
        db.session.commit()
        return {'action': action, 'rule': rule.to_dict()}

    @staticmethod
    def update_matrix_rule(
        rule_id: int,
        payload: dict,
        actor_user_id: int | None = None,
        ip_address: str | None = None,
    ) -> dict:
        rule = db.session.get(RolePermissionMatrix, rule_id)
        if not rule:
            raise RbacNotFoundError(f"Matrix rule #{rule_id} not found.")

        data = validate_matrix_rule_payload(payload, partial=True)
        next_role = data.get('role_name', rule.role_name)
        next_perm = data.get('permission_key', rule.permission_key)
        next_scope = data.get('resource_scope', rule.resource_scope)

        dup = RolePermissionMatrix.query.filter_by(
            role_name=next_role,
            permission_key=next_perm,
            resource_scope=next_scope,
        ).first()
        if dup and dup.id != rule.id:
            raise RbacConflictError(
                f"Another matrix rule already exists for {next_role} / {next_perm} / {next_scope}."
            )

        rule.role_name = next_role
        rule.permission_key = next_perm
        rule.resource_scope = next_scope
        if 'effect' in data:
            rule.effect = data['effect']
        if 'risk_tier' in data and data['risk_tier'] is not None:
            rule.risk_tier = classify_action_risk(next_perm, data['risk_tier'])['risk_tier']
        if 'requires_maker_checker' in data:
            rule.requires_maker_checker = data['requires_maker_checker']
        if 'min_checker_quorum' in data:
            rule.min_checker_quorum = data['min_checker_quorum']
        if 'description' in data:
            rule.description = data['description']
        if 'active' in data:
            rule.active = data['active']
        rule.updated_at = _utcnow()

        _record_sensitive_audit(
            actor_user_id=actor_user_id,
            actor_role='ADMIN',
            target_user_id=None,
            permission_key=rule.permission_key,
            resource_scope=rule.resource_scope,
            decision='EXECUTED',
            risk_tier=rule.risk_tier,
            reason_code='MATRIX_RULE_UPDATED',
            context={'rule_ref': rule.rule_ref, 'role_name': rule.role_name},
            ip_address=ip_address,
        )
        db.session.commit()
        return rule.to_dict()

    @staticmethod
    def delete_matrix_rule(
        rule_id: int,
        actor_user_id: int | None = None,
        ip_address: str | None = None,
    ) -> dict:
        rule = db.session.get(RolePermissionMatrix, rule_id)
        if not rule:
            raise RbacNotFoundError(f"Matrix rule #{rule_id} not found.")
        rule_dict = rule.to_dict()
        db.session.delete(rule)
        _record_sensitive_audit(
            actor_user_id=actor_user_id,
            actor_role='ADMIN',
            target_user_id=None,
            permission_key=rule_dict['permission_key'],
            resource_scope=rule_dict['resource_scope'],
            decision='EXECUTED',
            risk_tier=rule_dict['risk_tier'],
            reason_code='MATRIX_RULE_DELETED',
            context={'rule_ref': rule_dict['rule_ref'], 'role_name': rule_dict['role_name']},
            ip_address=ip_address,
        )
        db.session.commit()
        return {'deleted_id': rule_id, 'rule_ref': rule_dict['rule_ref']}

    @staticmethod
    def preview_policy_diff(payload: dict) -> dict:
        if not isinstance(payload, dict) or not isinstance(payload.get('proposed_rules'), list):
            raise RbacValidationError("proposed_rules list is required.")
        proposed_clean = []
        for item in payload['proposed_rules']:
            validated = validate_matrix_rule_payload(item, partial=False)
            risk_info = classify_action_risk(validated['permission_key'], validated.get('risk_tier'))
            proposed_clean.append({
                'role_name': validated['role_name'],
                'permission_key': validated['permission_key'],
                'resource_scope': validated['resource_scope'],
                'effect': validated['effect'],
                'risk_tier': risk_info['risk_tier'],
                'requires_maker_checker': validated.get(
                    'requires_maker_checker',
                    risk_info['requires_maker_checker'],
                ),
                'min_checker_quorum': validated.get(
                    'min_checker_quorum',
                    risk_info['recommended_quorum'] if risk_info['requires_maker_checker'] else 1,
                ),
                'active': validated.get('active', True),
            })

        current_rules = [r.to_dict() for r in RolePermissionMatrix.query.all()]
        return evaluate_policy_diff(current_rules, proposed_clean)

    # ------------------------------------------------------------------
    # User Scoped Grants & Time-Bounded Elevations
    # ------------------------------------------------------------------
    @staticmethod
    def list_user_grants(
        user_id: int | None = None,
        permission_key: str | None = None,
        include_expired: bool = False,
        include_revoked: bool = False,
    ) -> list[dict]:
        query = UserScopedGrant.query
        if user_id is not None:
            query = query.filter(UserScopedGrant.user_id == parse_int(user_id, 'user_id', min_val=1))
        if permission_key:
            query = query.filter(UserScopedGrant.permission_key.ilike(f"%{permission_key.strip()}%"))
        if not include_revoked:
            query = query.filter(UserScopedGrant.revoked.is_(False))

        now = _utcnow()
        rows = query.order_by(UserScopedGrant.created_at.desc(), UserScopedGrant.id.desc()).all()
        result = []
        for row in rows:
            if not include_expired and row.expires_at and row.expires_at <= now:
                continue
            result.append(row.to_dict())
        return result

    @staticmethod
    def grant_user_override(
        payload: dict,
        actor_user_id: int | None = None,
        maker_checker_request_id: int | None = None,
        ip_address: str | None = None,
    ) -> dict:
        data = validate_user_grant_payload(payload)
        target_user = _require_user(data['user_id'], 'Target user')

        if data['grant_ref']:
            dup = UserScopedGrant.query.filter_by(grant_ref=data['grant_ref']).first()
            if dup:
                raise RbacConflictError(f"grant_ref '{data['grant_ref']}' is already in use.")

        risk_info = classify_action_risk(data['permission_key'])
        grant_ref = data['grant_ref'] or f"GRT-{target_user.id}-{uuid.uuid4().hex[:6].upper()}"

        grant = UserScopedGrant(
            grant_ref=grant_ref,
            user_id=target_user.id,
            permission_key=data['permission_key'],
            resource_scope=data['resource_scope'],
            effect=data['effect'],
            elevation_mode=data['elevation_mode'],
            reason=data['reason'],
            granted_by_user_id=actor_user_id,
            maker_checker_request_id=maker_checker_request_id,
            starts_at=data['starts_at'],
            expires_at=data['expires_at'],
        )
        db.session.add(grant)
        db.session.flush()

        _record_sensitive_audit(
            actor_user_id=actor_user_id,
            actor_role='ADMIN',
            target_user_id=target_user.id,
            permission_key=grant.permission_key,
            resource_scope=grant.resource_scope,
            decision='EXECUTED',
            risk_tier=risk_info['risk_tier'],
            reason_code=f"GRANT_{grant.elevation_mode}_{grant.effect}",
            context={
                'grant_ref': grant.grant_ref,
                'expires_at': grant.expires_at.isoformat() if grant.expires_at else None,
                'maker_checker_request_id': maker_checker_request_id,
            },
            ip_address=ip_address,
        )
        db.session.commit()
        return grant.to_dict()

    @staticmethod
    def revoke_user_grant(
        grant_id: int,
        actor_user_id: int | None = None,
        reason: str | None = None,
        ip_address: str | None = None,
    ) -> dict:
        grant = db.session.get(UserScopedGrant, grant_id)
        if not grant:
            raise RbacNotFoundError(f"User scoped grant #{grant_id} not found.")
        if grant.revoked:
            raise RbacConflictError(f"Grant {grant.grant_ref} is already revoked.")

        grant.revoked = True
        grant.revoked_at = _utcnow()
        grant.revoked_by_user_id = actor_user_id
        grant.revoke_reason = (str(reason or 'Revoked by administrator').strip())[:255]

        risk_info = classify_action_risk(grant.permission_key)
        _record_sensitive_audit(
            actor_user_id=actor_user_id,
            actor_role='ADMIN',
            target_user_id=grant.user_id,
            permission_key=grant.permission_key,
            resource_scope=grant.resource_scope,
            decision='REVOKED',
            risk_tier=risk_info['risk_tier'],
            reason_code='USER_GRANT_REVOKED',
            context={'grant_ref': grant.grant_ref, 'revoke_reason': grant.revoke_reason},
            ip_address=ip_address,
        )
        db.session.commit()
        return grant.to_dict()

    # ------------------------------------------------------------------
    # Effective Capability Evaluation
    # ------------------------------------------------------------------
    @staticmethod
    def evaluate_user_capability(
        user_id: int,
        permission_key: str,
        resource_scope: str = 'GLOBAL',
        has_approved_maker_checker: bool = False,
        actor_user_id: int | None = None,
        record_audit: bool = True,
        ip_address: str | None = None,
    ) -> dict:
        target_user = _require_user(user_id, 'Target user')
        clean_perm = validate_permission_key(permission_key, allow_wildcard=False)
        clean_scope = validate_resource_scope(resource_scope)

        role_rules = RolePermissionMatrix.query.filter_by(
            role_name=(target_user.role or 'CUSTOMER').upper(),
            active=True,
        ).all()
        user_grants = UserScopedGrant.query.filter_by(
            user_id=target_user.id,
            revoked=False,
        ).all()

        resolution = resolve_effective_permission(
            role_name=target_user.role,
            permission_key=clean_perm,
            resource_scope=clean_scope,
            role_rules=role_rules,
            user_grants=user_grants,
            has_approved_maker_checker=has_approved_maker_checker,
        )
        resolution['user_id'] = target_user.id
        resolution['user_email'] = target_user.email

        if record_audit:
            _record_sensitive_audit(
                actor_user_id=actor_user_id or target_user.id,
                actor_role=(target_user.role or 'UNKNOWN').upper(),
                target_user_id=target_user.id,
                permission_key=clean_perm,
                resource_scope=clean_scope,
                decision=resolution['decision'],
                risk_tier=resolution['risk_tier'],
                reason_code=resolution['reason_code'],
                context={
                    'matched_source': resolution['matched_source'],
                    'matched_ref': resolution['matched_ref'],
                },
                ip_address=ip_address,
            )
            db.session.commit()

        return resolution

    @staticmethod
    def get_user_effective_capabilities(user_id: int, resource_scope: str = 'GLOBAL') -> dict:
        target_user = _require_user(user_id, 'Target user')
        clean_scope = validate_resource_scope(resource_scope)

        role_rules = RolePermissionMatrix.query.filter_by(active=True).all()
        user_grants = UserScopedGrant.query.filter_by(user_id=target_user.id, revoked=False).all()

        # Collect all concrete (non-wildcard) permission keys in catalog & user grants
        known_keys = set()
        for r in role_rules:
            if '*' not in r.permission_key:
                known_keys.add(r.permission_key)
        for g_obj in user_grants:
            if '*' not in g_obj.permission_key:
                known_keys.add(g_obj.permission_key)

        capabilities = []
        for perm in sorted(known_keys):
            res = resolve_effective_permission(
                role_name=target_user.role,
                permission_key=perm,
                resource_scope=clean_scope,
                role_rules=role_rules,
                user_grants=user_grants,
            )
            capabilities.append(res)

        return {
            'user_id': target_user.id,
            'user_email': target_user.email,
            'role_name': target_user.role,
            'resource_scope': clean_scope,
            'capabilities': capabilities,
            'active_grants_count': sum(1 for g_obj in user_grants if g_obj.is_currently_active()),
        }

    # ------------------------------------------------------------------
    # Maker-Checker Dual-Approval Queue
    # ------------------------------------------------------------------
    @staticmethod
    def initiate_maker_checker_request(
        payload: dict,
        maker_user_id: int,
        ip_address: str | None = None,
    ) -> dict:
        maker = _require_user(maker_user_id, 'Maker admin')
        data = validate_maker_checker_create_payload(payload)

        if data['target_user_id'] is not None:
            _require_user(data['target_user_id'], 'Target user')

        if data['request_ref']:
            dup = MakerCheckerRequest.query.filter_by(request_ref=data['request_ref']).first()
            if dup:
                raise RbacConflictError(f"request_ref '{data['request_ref']}' already exists.")

        risk_info = classify_action_risk(data['permission_key'], explicit_risk_tier=data.get('risk_tier'))
        risk_tier = risk_info['risk_tier']
        required_quorum = data['required_quorum'] or risk_info['recommended_quorum']
        sla_hours = data['sla_hours'] or risk_info['default_sla_hours']

        now = _utcnow()
        req = MakerCheckerRequest(
            request_ref=data['request_ref'] or f"MCR-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}",
            action_type=data['action_type'],
            permission_key=data['permission_key'],
            resource_scope=data['resource_scope'],
            risk_tier=risk_tier,
            target_user_id=data['target_user_id'],
            maker_user_id=maker.id,
            required_quorum=required_quorum,
            approvals_count=0,
            approver_ids_json='[]',
            payload_json=json.dumps(data['payload'], sort_keys=True),
            justification=data['justification'],
            status='PENDING',
            sla_deadline_at=now + timedelta(hours=sla_hours),
        )
        db.session.add(req)
        db.session.flush()

        _record_sensitive_audit(
            actor_user_id=maker.id,
            actor_role=(maker.role or 'ADMIN').upper(),
            target_user_id=req.target_user_id,
            permission_key=req.permission_key,
            resource_scope=req.resource_scope,
            decision='CHALLENGE_REQUIRED',
            risk_tier=req.risk_tier,
            reason_code='MAKER_CHECKER_INITIATED',
            context={'request_ref': req.request_ref, 'action_type': req.action_type, 'required_quorum': required_quorum},
            ip_address=ip_address,
        )
        db.session.commit()
        return req.to_dict()

    @staticmethod
    def list_maker_checker_requests(
        status: str | None = None,
        risk_tier: str | None = None,
        maker_user_id: int | None = None,
    ) -> list[dict]:
        query = MakerCheckerRequest.query
        if status:
            norm_status = validate_enum(status, MC_STATUSES, 'status')
            query = query.filter(MakerCheckerRequest.status == norm_status)
        if risk_tier:
            norm_risk = validate_enum(risk_tier, RISK_TIERS, 'risk_tier')
            query = query.filter(MakerCheckerRequest.risk_tier == norm_risk)
        if maker_user_id is not None:
            query = query.filter(MakerCheckerRequest.maker_user_id == parse_int(maker_user_id, 'maker_user_id', min_val=1))

        rows = query.order_by(MakerCheckerRequest.created_at.desc(), MakerCheckerRequest.id.desc()).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def get_maker_checker_request(request_id: int) -> dict:
        req = db.session.get(MakerCheckerRequest, request_id)
        if not req:
            raise RbacNotFoundError(f"Maker-checker request #{request_id} not found.")
        return req.to_dict()

    @staticmethod
    def decide_maker_checker_request(
        request_id: int,
        checker_user_id: int,
        payload: dict,
        ip_address: str | None = None,
    ) -> dict:
        checker = _require_user(checker_user_id, 'Checker admin')
        req = db.session.get(MakerCheckerRequest, request_id)
        if not req:
            raise RbacNotFoundError(f"Maker-checker request #{request_id} not found.")

        # Strict separation of duties guard
        prevent_self_approval(req.maker_user_id, checker.id)

        if req.status not in ('PENDING', 'PARTIALLY_APPROVED'):
            raise RbacConflictError(
                f"Request {req.request_ref} cannot be decided in status '{req.status}'."
            )

        now = _utcnow()
        if req.sla_deadline_at and req.sla_deadline_at < now:
            req.status = 'EXPIRED'
            req.updated_at = now
            db.session.commit()
            raise RbacConflictError(f"Request {req.request_ref} has exceeded its SLA deadline and expired.")

        decision_data = validate_maker_checker_decision_payload(payload)
        decision = decision_data['decision']
        notes = decision_data['decision_notes']

        if decision == 'REJECT':
            req.checker_user_id = checker.id
            req.status = 'REJECTED'
            req.decision_notes = notes
            req.decided_at = now
            req.updated_at = now

            _record_sensitive_audit(
                actor_user_id=checker.id,
                actor_role=(checker.role or 'ADMIN').upper(),
                target_user_id=req.target_user_id,
                permission_key=req.permission_key,
                resource_scope=req.resource_scope,
                decision='DENIED',
                risk_tier=req.risk_tier,
                reason_code='MAKER_CHECKER_REJECTED',
                context={'request_ref': req.request_ref, 'notes': notes},
                ip_address=ip_address,
            )
            db.session.commit()
            return {'request': req.to_dict(), 'executed_artifact': None}

        # APPROVE flow with quorum tracking
        try:
            approver_ids = json.loads(req.approver_ids_json or '[]')
        except (TypeError, ValueError):
            approver_ids = []

        prevent_duplicate_checker(approver_ids, checker.id)
        approver_ids.append(checker.id)

        q_status = check_quorum(approver_ids, req.required_quorum, req.maker_user_id)
        req.approver_ids_json = json.dumps(q_status['valid_approver_ids'])
        req.approvals_count = q_status['approvals_count']
        req.checker_user_id = checker.id
        if notes:
            req.decision_notes = notes
        req.updated_at = now

        executed_artifact = None
        if not q_status['quorum_met']:
            req.status = 'PARTIALLY_APPROVED'
            _record_sensitive_audit(
                actor_user_id=checker.id,
                actor_role=(checker.role or 'ADMIN').upper(),
                target_user_id=req.target_user_id,
                permission_key=req.permission_key,
                resource_scope=req.resource_scope,
                decision='CHALLENGE_REQUIRED',
                risk_tier=req.risk_tier,
                reason_code='MAKER_CHECKER_PARTIAL_APPROVAL',
                context={
                    'request_ref': req.request_ref,
                    'approvals_count': req.approvals_count,
                    'required_quorum': req.required_quorum,
                },
                ip_address=ip_address,
            )
            db.session.commit()
            return {'request': req.to_dict(), 'executed_artifact': None}

        # Quorum met -> approve and execute side effect if applicable
        req.status = 'APPROVED'
        req.decided_at = now

        try:
            action_payload = json.loads(req.payload_json or '{}')
        except (TypeError, ValueError):
            action_payload = {}

        if req.action_type == 'GRANT_ELEVATION':
            grant_payload = {
                'user_id': action_payload.get('user_id') or req.target_user_id,
                'permission_key': req.permission_key,
                'resource_scope': req.resource_scope,
                'effect': action_payload.get('effect', 'ALLOW'),
                'elevation_mode': action_payload.get('elevation_mode', 'TIME_BOUNDED'),
                'ttl_minutes': action_payload.get('ttl_minutes', 60),
                'expires_at': action_payload.get('expires_at'),
                'reason': req.justification[:255],
            }
            executed_artifact = RbacGovernanceService._create_grant_in_tx(
                grant_payload,
                actor_user_id=checker.id,
                maker_checker_request_id=req.id,
            )
            req.status = 'EXECUTED'
            req.executed_at = now
        elif req.action_type == 'REVOKE_GRANT':
            grant_id = parse_int(action_payload.get('grant_id'), 'grant_id', min_val=1)
            grant = db.session.get(UserScopedGrant, grant_id)
            if not grant:
                raise RbacNotFoundError(f"Target grant #{grant_id} not found for revocation.")
            if not grant.revoked:
                grant.revoked = True
                grant.revoked_at = now
                grant.revoked_by_user_id = checker.id
                grant.revoke_reason = req.justification[:255]
            executed_artifact = grant.to_dict()
            req.status = 'EXECUTED'
            req.executed_at = now
        elif req.action_type == 'MATRIX_RULE_UPSERT':
            rule_payload = {
                'role_name': action_payload.get('role_name'),
                'permission_key': req.permission_key,
                'resource_scope': req.resource_scope,
                'effect': action_payload.get('effect', 'ALLOW'),
                'risk_tier': req.risk_tier,
                'requires_maker_checker': action_payload.get('requires_maker_checker', True),
                'min_checker_quorum': action_payload.get('min_checker_quorum', req.required_quorum),
                'description': action_payload.get('description') or req.justification[:255],
                'upsert': True,
            }
            executed_artifact = RbacGovernanceService._upsert_rule_in_tx(
                rule_payload,
                actor_user_id=checker.id,
            )
            req.status = 'EXECUTED'
            req.executed_at = now
        elif req.action_type == 'MATRIX_RULE_DELETE':
            rule_id = parse_int(action_payload.get('rule_id'), 'rule_id', min_val=1)
            rule = db.session.get(RolePermissionMatrix, rule_id)
            if not rule:
                raise RbacNotFoundError(f"Target matrix rule #{rule_id} not found for deletion.")
            executed_artifact = {'deleted_rule_ref': rule.rule_ref, 'deleted_id': rule.id}
            db.session.delete(rule)
            req.status = 'EXECUTED'
            req.executed_at = now

        _record_sensitive_audit(
            actor_user_id=checker.id,
            actor_role=(checker.role or 'ADMIN').upper(),
            target_user_id=req.target_user_id,
            permission_key=req.permission_key,
            resource_scope=req.resource_scope,
            decision='EXECUTED' if req.status == 'EXECUTED' else 'ALLOWED',
            risk_tier=req.risk_tier,
            reason_code=f"MAKER_CHECKER_{req.status}",
            context={
                'request_ref': req.request_ref,
                'approver_ids': q_status['valid_approver_ids'],
                'action_type': req.action_type,
            },
            ip_address=ip_address,
        )
        db.session.commit()
        return {'request': req.to_dict(), 'executed_artifact': executed_artifact}

    @staticmethod
    def _create_grant_in_tx(
        payload: dict,
        actor_user_id: int,
        maker_checker_request_id: int,
    ) -> dict:
        data = validate_user_grant_payload(payload)
        target_user = _require_user(data['user_id'], 'Target user')
        grant = UserScopedGrant(
            grant_ref=data['grant_ref'] or f"GRT-{target_user.id}-{uuid.uuid4().hex[:6].upper()}",
            user_id=target_user.id,
            permission_key=data['permission_key'],
            resource_scope=data['resource_scope'],
            effect=data['effect'],
            elevation_mode=data['elevation_mode'],
            reason=data['reason'],
            granted_by_user_id=actor_user_id,
            maker_checker_request_id=maker_checker_request_id,
            starts_at=data['starts_at'],
            expires_at=data['expires_at'],
        )
        db.session.add(grant)
        db.session.flush()
        return grant.to_dict()

    @staticmethod
    def _upsert_rule_in_tx(payload: dict, actor_user_id: int) -> dict:
        data = validate_matrix_rule_payload(payload, partial=False)
        existing = RolePermissionMatrix.query.filter_by(
            role_name=data['role_name'],
            permission_key=data['permission_key'],
            resource_scope=data['resource_scope'],
        ).first()
        risk_info = classify_action_risk(data['permission_key'], data.get('risk_tier'))
        if existing:
            existing.effect = data['effect']
            existing.risk_tier = risk_info['risk_tier']
            existing.requires_maker_checker = bool(
                data.get('requires_maker_checker', risk_info['requires_maker_checker'])
            )
            existing.min_checker_quorum = int(data.get('min_checker_quorum', 1))
            existing.description = data.get('description')
            existing.active = True
            existing.updated_at = _utcnow()
            db.session.flush()
            return existing.to_dict()

        rule = RolePermissionMatrix(
            rule_ref=f"RMX-{data['role_name'][:4]}-{uuid.uuid4().hex[:6].upper()}",
            role_name=data['role_name'],
            permission_key=data['permission_key'],
            resource_scope=data['resource_scope'],
            effect=data['effect'],
            risk_tier=risk_info['risk_tier'],
            requires_maker_checker=bool(
                data.get('requires_maker_checker', risk_info['requires_maker_checker'])
            ),
            min_checker_quorum=int(data.get('min_checker_quorum', 1)),
            description=data.get('description'),
            active=True,
            created_by_user_id=actor_user_id,
        )
        db.session.add(rule)
        db.session.flush()
        return rule.to_dict()

    # ------------------------------------------------------------------
    # Sensitive Audit Explorer & Chain Integrity
    # ------------------------------------------------------------------
    @staticmethod
    def list_sensitive_audits(
        decision: str | None = None,
        risk_tier: str | None = None,
        actor_user_id: int | None = None,
        permission_key: str | None = None,
        limit: int = 100,
    ) -> list[dict]:
        query = SensitiveAccessAudit.query
        if decision:
            query = query.filter(
                SensitiveAccessAudit.decision == validate_enum(decision, AUDIT_DECISIONS, 'decision')
            )
        if risk_tier:
            query = query.filter(
                SensitiveAccessAudit.risk_tier == validate_enum(risk_tier, RISK_TIERS, 'risk_tier')
            )
        if actor_user_id is not None:
            query = query.filter(
                SensitiveAccessAudit.actor_user_id == parse_int(actor_user_id, 'actor_user_id', min_val=1)
            )
        if permission_key:
            query = query.filter(SensitiveAccessAudit.permission_key.ilike(f"%{permission_key.strip()}%"))

        safe_limit = max(1, min(int(limit or 100), 500))
        rows = query.order_by(SensitiveAccessAudit.id.desc()).limit(safe_limit).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def verify_audit_chain() -> dict:
        rows = SensitiveAccessAudit.query.order_by(SensitiveAccessAudit.id.asc()).all()
        expected_prev = GENESIS_AUDIT_HASH
        broken_links = []

        for row in rows:
            expected_hash = row.compute_digest()
            if row.prev_hash != expected_prev or row.record_hash != expected_hash:
                broken_links.append({
                    'id': row.id,
                    'audit_ref': row.audit_ref,
                    'prev_hash_ok': row.prev_hash == expected_prev,
                    'record_hash_ok': row.record_hash == expected_hash,
                })
            expected_prev = row.record_hash

        return {
            'total_records': len(rows),
            'chain_valid': len(broken_links) == 0,
            'broken_links': broken_links,
            'latest_hash': expected_prev,
        }

    @staticmethod
    def get_governance_overview() -> dict:
        now = _utcnow()
        active_rules = RolePermissionMatrix.query.filter_by(active=True).count()
        total_rules = RolePermissionMatrix.query.count()
        mc_rules = RolePermissionMatrix.query.filter_by(active=True, requires_maker_checker=True).count()

        all_unrevoked_grants = UserScopedGrant.query.filter_by(revoked=False).all()
        active_grants = [g_obj for g_obj in all_unrevoked_grants if g_obj.is_currently_active(now)]
        breakglass_active = [g_obj for g_obj in active_grants if g_obj.elevation_mode == 'EMERGENCY_BREAKGLASS']

        pending_requests = MakerCheckerRequest.query.filter(
            MakerCheckerRequest.status.in_(('PENDING', 'PARTIALLY_APPROVED'))
        ).all()
        sla_breached_count = sum(
            1 for r in pending_requests if r.sla_deadline_at and r.sla_deadline_at < now
        )

        denied_audits = SensitiveAccessAudit.query.filter_by(decision='DENIED').count()
        critical_audits = SensitiveAccessAudit.query.filter_by(risk_tier='CRITICAL').count()
        chain_check = RbacGovernanceService.verify_audit_chain()

        return {
            'matrix': {
                'total_rules': total_rules,
                'active_rules': active_rules,
                'dual_control_rules': mc_rules,
            },
            'grants': {
                'active_grants': len(active_grants),
                'emergency_breakglass_active': len(breakglass_active),
            },
            'maker_checker': {
                'pending_queue_count': len(pending_requests),
                'sla_breached_count': sla_breached_count,
            },
            'audits': {
                'total_records': chain_check['total_records'],
                'denied_count': denied_audits,
                'critical_events_count': critical_audits,
                'chain_valid': chain_check['chain_valid'],
            },
        }
