"""
FIXCONNECT - Communications Templates Service Layer
Business logic for DLT-compliant template CRUD, versioned A/B variants,
approval gating, dry-run render previews, dispatch simulation, and CTR analytics.
"""

import json
from typing import Any, Dict, List, Optional
from uuid import uuid4

from backend.extensions import db
from backend.domains.comms_templates.models import (
    CHANNELS,
    DELIVERY_STATUSES,
    EVENT_TRIGGERS,
    TEMPLATE_STATUSES,
    CommsRenderAuditLog,
    CommsTemplate,
    CommsTemplateVariant,
)
from backend.domains.comms_templates.template_engine import (
    CommsTemplateError,
    compute_variant_analytics,
    mask_recipient,
    select_ab_variant,
    strict_render_template,
    validate_dlt_template_id,
)
from backend.domains.comms_templates.validators import (
    validate_render_payload,
    validate_template_create_payload,
    validate_template_update_payload,
    validate_variant_payload,
)


def _new_ref(prefix: str) -> str:
    return f"{prefix}-{uuid4().hex[:10].upper()}"


class CommsTemplateService:
    """Service orchestrating communications templates, A/B variants, and audit telemetry."""

    @staticmethod
    def _get_template_or_404(template_id: int) -> CommsTemplate:
        tpl = db.session.get(CommsTemplate, template_id)
        if not tpl:
            raise CommsTemplateError(f"Template #{template_id} not found", status_code=404)
        return tpl

    @staticmethod
    def create_template(data: Dict[str, Any], actor_user_id: Optional[int] = None) -> Dict[str, Any]:
        cleaned = validate_template_create_payload(data)
        existing = CommsTemplate.query.filter_by(template_code=cleaned['template_code']).first()
        if existing:
            raise CommsTemplateError(
                f"template_code '{cleaned['template_code']}' already exists",
                status_code=409,
            )

        tpl = CommsTemplate(
            template_code=cleaned['template_code'],
            name=cleaned['name'],
            channel=cleaned['channel'],
            event_trigger=cleaned['event_trigger'],
            dlt_template_id=cleaned['dlt_template_id'],
            required_vars_json=json.dumps(cleaned['required_vars']),
            active_version=1,
            status='DRAFT',
            created_by_user_id=actor_user_id,
        )
        db.session.add(tpl)
        db.session.commit()
        return tpl.to_dict(include_variants=True)

    @staticmethod
    def list_templates(
        channel: Optional[str] = None,
        event_trigger: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        query = CommsTemplate.query
        if channel:
            ch = str(channel).strip().upper()
            if ch not in CHANNELS:
                raise CommsTemplateError(f"Invalid channel filter '{channel}'")
            query = query.filter_by(channel=ch)
        if event_trigger:
            ev = str(event_trigger).strip().upper()
            if ev not in EVENT_TRIGGERS:
                raise CommsTemplateError(f"Invalid event_trigger filter '{event_trigger}'")
            query = query.filter_by(event_trigger=ev)
        if status:
            st = str(status).strip().upper()
            if st not in TEMPLATE_STATUSES:
                raise CommsTemplateError(f"Invalid status filter '{status}'")
            query = query.filter_by(status=st)

        rows = query.order_by(CommsTemplate.created_at.desc(), CommsTemplate.id.desc()).all()
        return [row.to_dict(include_variants=True) for row in rows]

    @staticmethod
    def get_template(template_id: int) -> Dict[str, Any]:
        tpl = CommsTemplateService._get_template_or_404(template_id)
        return tpl.to_dict(include_variants=True)

    @staticmethod
    def update_template(template_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        tpl = CommsTemplateService._get_template_or_404(template_id)
        if tpl.status == 'ARCHIVED':
            raise CommsTemplateError("Archived templates cannot be modified", status_code=409)

        cleaned = validate_template_update_payload(data, tpl.channel, tpl.dlt_template_id)

        if 'name' in cleaned:
            tpl.name = cleaned['name']
        if 'event_trigger' in cleaned:
            tpl.event_trigger = cleaned['event_trigger']
        if 'dlt_template_id' in cleaned:
            if cleaned['dlt_template_id'] != tpl.dlt_template_id and tpl.status == 'APPROVED':
                tpl.status = 'DRAFT'
            tpl.dlt_template_id = cleaned['dlt_template_id']
        if 'required_vars' in cleaned:
            tpl.required_vars_json = json.dumps(cleaned['required_vars'])

        db.session.commit()
        return tpl.to_dict(include_variants=True)

    @staticmethod
    def archive_template(template_id: int) -> Dict[str, Any]:
        tpl = CommsTemplateService._get_template_or_404(template_id)
        tpl.status = 'ARCHIVED'
        for variant in tpl.variants:
            variant.is_active = False
        db.session.commit()
        return tpl.to_dict(include_variants=True)

    @staticmethod
    def publish_variant(template_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        tpl = CommsTemplateService._get_template_or_404(template_id)
        if tpl.status == 'ARCHIVED':
            raise CommsTemplateError("Cannot publish variants for an archived template", status_code=409)

        cleaned = validate_variant_payload(data, tpl.channel)

        if cleaned['bump_version']:
            tpl.active_version = int(tpl.active_version) + 1
            version_num = tpl.active_version
            if tpl.status == 'APPROVED':
                tpl.status = 'DRAFT'
        elif cleaned['version_num'] is not None:
            version_num = cleaned['version_num']
            if version_num > tpl.active_version:
                tpl.active_version = version_num
        else:
            version_num = int(tpl.active_version)

        if cleaned['deactivate_prior']:
            prior_active = CommsTemplateVariant.query.filter_by(
                template_id=tpl.id,
                language=cleaned['language'],
                variant_label=cleaned['variant_label'],
                is_active=True,
            ).all()
            for prior in prior_active:
                prior.is_active = False

        variant = CommsTemplateVariant(
            variant_ref=_new_ref('VAR'),
            template_id=tpl.id,
            language=cleaned['language'],
            variant_label=cleaned['variant_label'],
            version_num=version_num,
            subject_line=cleaned['subject_line'],
            body_text=cleaned['body_text'],
            traffic_weight_pct=cleaned['traffic_weight_pct'],
            is_active=True,
        )
        db.session.add(variant)
        db.session.commit()
        return {
            'variant': variant.to_dict(),
            'template': tpl.to_dict(include_variants=True),
            'extracted_placeholders': cleaned['extracted_placeholders'],
        }

    @staticmethod
    def approve_template(template_id: int) -> Dict[str, Any]:
        tpl = CommsTemplateService._get_template_or_404(template_id)
        if tpl.status == 'ARCHIVED':
            raise CommsTemplateError("Archived templates cannot be approved", status_code=409)

        validate_dlt_template_id(tpl.channel, tpl.dlt_template_id)

        active_variants = [v for v in tpl.variants if v.is_active]
        if not active_variants:
            raise CommsTemplateError(
                "Template must have at least one active variant before approval"
            )

        tpl.status = 'APPROVED'
        db.session.commit()
        return tpl.to_dict(include_variants=True)

    @staticmethod
    def _pick_variant(
        tpl: CommsTemplate,
        language: str,
        variant_label: Optional[str],
        dispatch_seed: str,
    ) -> CommsTemplateVariant:
        candidates = [
            v for v in tpl.variants
            if v.is_active and v.language == language
        ]
        if not candidates:
            raise CommsTemplateError(
                f"No active variant found for template '{tpl.template_code}' in language '{language}'",
                status_code=404,
            )

        if variant_label:
            pinned = [v for v in candidates if v.variant_label == variant_label]
            if not pinned:
                raise CommsTemplateError(
                    f"Active variant '{variant_label}' not found for language '{language}'",
                    status_code=404,
                )
            return sorted(pinned, key=lambda v: v.version_num, reverse=True)[0]

        return select_ab_variant(candidates, dispatch_seed)

    @staticmethod
    def dry_run_render(template_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        tpl = CommsTemplateService._get_template_or_404(template_id)
        cleaned = validate_render_payload(data, require_recipient=False)
        variant = CommsTemplateService._pick_variant(
            tpl,
            cleaned['language'],
            cleaned['variant_label'],
            cleaned['dispatch_seed'],
        )

        rendered = strict_render_template(
            body_text=variant.body_text,
            variables=cleaned['variables'],
            channel=tpl.channel,
            subject_line=variant.subject_line,
            required_vars=tpl.get_required_vars(),
        )

        masked = mask_recipient(cleaned['recipient'], tpl.channel)
        preview_text = (
            f"[{rendered['rendered_subject']}] {rendered['rendered_body']}"
            if rendered['rendered_subject']
            else rendered['rendered_body']
        )

        audit = CommsRenderAuditLog(
            audit_ref=_new_ref('AUD'),
            template_id=tpl.id,
            variant_id=variant.id,
            channel=tpl.channel,
            language=variant.language,
            recipient_masked=masked,
            rendered_preview=preview_text,
            delivery_status='RENDERED',
        )
        db.session.add(audit)
        db.session.commit()

        return {
            'template_id': tpl.id,
            'template_code': tpl.template_code,
            'channel': tpl.channel,
            'dlt_template_id': tpl.dlt_template_id,
            'selected_variant': variant.to_dict(),
            'rendered_subject': rendered['rendered_subject'],
            'rendered_body': rendered['rendered_body'],
            'placeholders_used': rendered['placeholders_used'],
            'sms_metrics': rendered['sms_metrics'],
            'audit_log': audit.to_dict(),
        }

    @staticmethod
    def simulate_dispatch(template_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        tpl = CommsTemplateService._get_template_or_404(template_id)
        if tpl.status != 'APPROVED':
            raise CommsTemplateError(
                f"Template '{tpl.template_code}' must be APPROVED before dispatch (current: {tpl.status})",
                status_code=409,
            )

        cleaned = validate_render_payload(data, require_recipient=True)
        variant = CommsTemplateService._pick_variant(
            tpl,
            cleaned['language'],
            cleaned['variant_label'],
            cleaned['dispatch_seed'],
        )

        rendered = strict_render_template(
            body_text=variant.body_text,
            variables=cleaned['variables'],
            channel=tpl.channel,
            subject_line=variant.subject_line,
            required_vars=tpl.get_required_vars(),
        )

        outcome = cleaned['simulate_outcome']
        variant.sent_count = int(variant.sent_count or 0) + 1
        if outcome == 'DELIVERED':
            variant.delivered_count = int(variant.delivered_count or 0) + 1
            if cleaned['clicked']:
                variant.clicked_count = int(variant.clicked_count or 0) + 1

        masked = mask_recipient(cleaned['recipient'], tpl.channel)
        preview_text = (
            f"[{rendered['rendered_subject']}] {rendered['rendered_body']}"
            if rendered['rendered_subject']
            else rendered['rendered_body']
        )

        audit = CommsRenderAuditLog(
            audit_ref=_new_ref('AUD'),
            template_id=tpl.id,
            variant_id=variant.id,
            channel=tpl.channel,
            language=variant.language,
            recipient_masked=masked,
            rendered_preview=preview_text,
            delivery_status=outcome,
        )
        db.session.add(audit)
        db.session.commit()

        return {
            'template_id': tpl.id,
            'template_code': tpl.template_code,
            'channel': tpl.channel,
            'dlt_template_id': tpl.dlt_template_id,
            'selected_variant': variant.to_dict(),
            'rendered_subject': rendered['rendered_subject'],
            'rendered_body': rendered['rendered_body'],
            'sms_metrics': rendered['sms_metrics'],
            'audit_log': audit.to_dict(),
        }

    @staticmethod
    def get_template_analytics(template_id: int) -> Dict[str, Any]:
        tpl = CommsTemplateService._get_template_or_404(template_id)
        analytics = compute_variant_analytics(tpl.variants)

        status_counts = {st: 0 for st in DELIVERY_STATUSES}
        for log in tpl.audit_logs:
            status_counts[log.delivery_status] = status_counts.get(log.delivery_status, 0) + 1

        return {
            'template_id': tpl.id,
            'template_code': tpl.template_code,
            'name': tpl.name,
            'channel': tpl.channel,
            'status': tpl.status,
            'active_version': tpl.active_version,
            **analytics,
            'audit_status_breakdown': status_counts,
        }

    @staticmethod
    def get_global_analytics() -> Dict[str, Any]:
        templates = CommsTemplate.query.all()
        all_variants = CommsTemplateVariant.query.all()
        overall = compute_variant_analytics(all_variants)

        by_channel: Dict[str, Dict[str, int]] = {
            ch: {'templates': 0, 'sent_count': 0, 'delivered_count': 0, 'clicked_count': 0}
            for ch in CHANNELS
        }
        for tpl in templates:
            bucket = by_channel[tpl.channel]
            bucket['templates'] += 1
            for v in tpl.variants:
                bucket['sent_count'] += int(v.sent_count or 0)
                bucket['delivered_count'] += int(v.delivered_count or 0)
                bucket['clicked_count'] += int(v.clicked_count or 0)

        return {
            'total_templates': len(templates),
            'approved_templates': sum(1 for t in templates if t.status == 'APPROVED'),
            'draft_templates': sum(1 for t in templates if t.status == 'DRAFT'),
            'archived_templates': sum(1 for t in templates if t.status == 'ARCHIVED'),
            'totals': overall['totals'],
            'winning_variant_ref': overall['winning_variant_ref'],
            'by_channel': by_channel,
        }

    @staticmethod
    def list_audit_logs(
        template_id: Optional[int] = None,
        channel: Optional[str] = None,
        delivery_status: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        query = CommsRenderAuditLog.query
        if template_id is not None:
            query = query.filter_by(template_id=template_id)
        if channel:
            ch = str(channel).strip().upper()
            if ch not in CHANNELS:
                raise CommsTemplateError(f"Invalid channel filter '{channel}'")
            query = query.filter_by(channel=ch)
        if delivery_status:
            st = str(delivery_status).strip().upper()
            if st not in DELIVERY_STATUSES:
                raise CommsTemplateError(f"Invalid delivery_status filter '{delivery_status}'")
            query = query.filter_by(delivery_status=st)

        safe_limit = max(1, min(int(limit or 50), 200))
        rows = query.order_by(CommsRenderAuditLog.created_at.desc(), CommsRenderAuditLog.id.desc()).limit(safe_limit).all()
        return [r.to_dict() for r in rows]
