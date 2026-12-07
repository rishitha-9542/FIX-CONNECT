"""
FIXCONNECT - Audit Compliance Business Service
"""

import uuid

from backend.domains.audit_compliance.models import (
    DataRetentionPolicy,
    DataSubjectRequest,
    RetentionPurgeLog,
    UserConsentReceipt,
)
from backend.domains.audit_compliance.validators import (
    VALID_DSAR_STATUSES,
    VALID_DSAR_TYPES,
    AuditComplianceError,
    validate_policy_payload,
)
from backend.extensions import db


class AuditComplianceService:

    @staticmethod
    def get_overview() -> dict:
        policies = DataRetentionPolicy.query.order_by(DataRetentionPolicy.id.desc()).all()
        consents = UserConsentReceipt.query.order_by(UserConsentReceipt.id.desc()).limit(50).all()
        dsars = DataSubjectRequest.query.order_by(DataSubjectRequest.id.desc()).limit(50).all()
        purges = RetentionPurgeLog.query.order_by(RetentionPurgeLog.id.desc()).limit(50).all()
        return {
            'kpis': {
                'active_policies': sum(1 for p in policies if p.is_active),
                'consent_receipts': len(consents),
                'open_dsar_requests': sum(1 for d in dsars if d.status == 'SUBMITTED'),
                'total_records_redacted': sum(p.records_redacted for p in purges),
            },
            'policies': [p.to_dict() for p in policies],
            'consents': [c.to_dict() for c in consents],
            'dsars': [d.to_dict() for d in dsars],
            'purge_logs': [p.to_dict() for p in purges],
        }

    @staticmethod
    def create_policy(payload: dict) -> dict:
        data = validate_policy_payload(payload)
        code = data['policy_code'] or f"POL-{data['data_category'][:4]}-{uuid.uuid4().hex[:4].upper()}"
        if DataRetentionPolicy.query.filter_by(policy_code=code).first():
            raise AuditComplianceError(f"Policy '{code}' already exists", 409)
        pol = DataRetentionPolicy(
            policy_code=code,
            data_category=data['data_category'],
            retention_days=data['retention_days'],
            purge_action=data['purge_action'],
            is_active=True,
        )
        db.session.add(pol)
        db.session.commit()
        return pol.to_dict()

    @staticmethod
    def record_consent(user_id: int, purpose_code: str, granted: bool, version_tag: str = 'v2.1') -> dict:
        if user_id <= 0 or not str(purpose_code or '').strip():
            raise AuditComplianceError("user_id and purpose_code required", 400)
        rec = UserConsentReceipt(
            consent_ref=f"CNS-{uuid.uuid4().hex[:10].upper()}",
            user_id=user_id,
            purpose_code=str(purpose_code).upper().strip()[:48],
            granted=bool(granted),
            version_tag=str(version_tag or 'v2.1')[:24],
        )
        db.session.add(rec)
        db.session.commit()
        return rec.to_dict()

    @staticmethod
    def submit_dsar(user_id: int, request_type: str) -> dict:
        rtype = str(request_type or '').upper().strip()
        if user_id <= 0 or rtype not in VALID_DSAR_TYPES:
            raise AuditComplianceError("Positive user_id and valid request_type required", 400)
        dsar = DataSubjectRequest(
            request_ref=f"DSAR-{uuid.uuid4().hex[:10].upper()}",
            user_id=user_id,
            request_type=rtype,
            status='SUBMITTED',
        )
        db.session.add(dsar)
        db.session.commit()
        return dsar.to_dict()

    @staticmethod
    def process_dsar(dsar_id: int, new_status: str) -> dict:
        st = str(new_status or '').upper().strip()
        if st not in VALID_DSAR_STATUSES:
            raise AuditComplianceError(f"Invalid DSAR status '{st}'", 400)
        dsar = db.session.get(DataSubjectRequest, dsar_id)
        if not dsar:
            raise AuditComplianceError("DSAR request not found", 404)
        dsar.status = st
        db.session.commit()
        return dsar.to_dict()

    @staticmethod
    def execute_purge(policy_id: int, records_redacted: int, admin_id: int) -> dict:
        pol = db.session.get(DataRetentionPolicy, policy_id)
        if not pol or not pol.is_active:
            raise AuditComplianceError("Active retention policy not found", 404)
        if records_redacted < 0:
            raise AuditComplianceError("records_redacted cannot be negative", 400)
        log = RetentionPurgeLog(
            purge_ref=f"PRG-{uuid.uuid4().hex[:10].upper()}",
            policy_id=pol.id,
            records_redacted=int(records_redacted),
            executed_by_admin_id=admin_id,
        )
        db.session.add(log)
        db.session.commit()
        return log.to_dict()
