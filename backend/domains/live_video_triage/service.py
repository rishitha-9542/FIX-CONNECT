"""
FIXCONNECT - Live Video Triage Service
"""

import uuid

from backend.domains.live_video_triage.models import (
    TriageDiagnosticFinding,
    TriageOutcomeMetric,
    TriagePreStageOrder,
    VideoTriageSession,
)
from backend.domains.live_video_triage.validators import (
    DOORSTEP_INSPECTION_CAP_INR,
    VideoTriageError,
    ZERO_BOOKING_FEE_INR,
    validate_assessment_payload,
    validate_session_payload,
)
from backend.extensions import db


class LiveVideoTriageService:
    @staticmethod
    def create_session(customer_id, appliance_type, symptom_summary, media_stream_token=''):
        appliance, symptom = validate_session_payload(customer_id, appliance_type, symptom_summary)
        token = (media_stream_token or '').strip() or f'RTC-{uuid.uuid4().hex[:10].upper()}'
        session_row = VideoTriageSession(
            session_ref=f'LVT-{uuid.uuid4().hex[:8].upper()}',
            customer_id=customer_id,
            appliance_type=appliance[:32],
            symptom_summary=symptom[:280],
            media_stream_token=token[:80],
            booking_fee_inr=ZERO_BOOKING_FEE_INR,
            status='QUEUED',
        )
        db.session.add(session_row)
        db.session.commit()
        return session_row.to_dict()

    @staticmethod
    def submit_assessment(
        session_id,
        technician_id,
        probable_fault_code,
        verdict,
        notes='',
        prestage_sku='',
        prestage_qty=1,
        prestage_unit_inr=0.0,
        hub_code='BLR-CENTRAL',
    ):
        session_row = db.session.get(VideoTriageSession, session_id)
        if not session_row:
            raise VideoTriageError('Video triage session not found', status_code=404)
        code, clean_verdict, sku = validate_assessment_payload(
            probable_fault_code,
            verdict,
            prestage_sku=prestage_sku,
            prestage_qty=prestage_qty,
            prestage_unit_inr=prestage_unit_inr,
        )

        inspection_cap = 0.0 if clean_verdict == 'DIY_SAFE_RESOLVED' else DOORSTEP_INSPECTION_CAP_INR
        session_row.status = 'RESOLVED_REMOTE' if clean_verdict == 'DIY_SAFE_RESOLVED' else 'ASSESSED'

        finding = TriageDiagnosticFinding(
            finding_ref=f'LVTF-{uuid.uuid4().hex[:8].upper()}',
            session_id=session_row.id,
            technician_id=technician_id,
            probable_fault_code=code[:32],
            verdict=clean_verdict,
            inspection_cap_inr=inspection_cap,
            notes=(notes or '')[:255],
        )
        db.session.add(finding)
        db.session.flush()

        prestage = None
        if clean_verdict == 'PARTS_PRE_STAGE_DISPATCH' and sku:
            prestage = TriagePreStageOrder(
                prestage_ref=f'LVTP-{uuid.uuid4().hex[:8].upper()}',
                session_id=session_row.id,
                sku_code=sku[:40],
                qty_reserved=prestage_qty,
                unit_price_inr=prestage_unit_inr,
                hub_code=(hub_code or 'BLR-CENTRAL').strip().upper()[:24],
                status='STAGED',
            )
            db.session.add(prestage)

        db.session.commit()
        return {
            'session': session_row.to_dict(),
            'finding': finding.to_dict(),
            'prestage_order': prestage.to_dict() if prestage else None,
        }

    @staticmethod
    def record_outcome(session_id, first_visit_fixed=True, visit_avoided=False, customer_rating=5):
        session_row = db.session.get(VideoTriageSession, session_id)
        if not session_row:
            raise VideoTriageError('Video triage session not found', status_code=404)
        if customer_rating < 1 or customer_rating > 5:
            raise VideoTriageError('Customer rating must be between 1 and 5')

        metric = TriageOutcomeMetric(
            metric_ref=f'LVTM-{uuid.uuid4().hex[:8].upper()}',
            session_id=session_row.id,
            first_visit_fixed=bool(first_visit_fixed),
            visit_avoided=bool(visit_avoided),
            customer_rating=customer_rating,
        )
        db.session.add(metric)
        db.session.commit()
        return metric.to_dict()

    @staticmethod
    def get_overview():
        sessions = VideoTriageSession.query.order_by(VideoTriageSession.id.desc()).all()
        findings = TriageDiagnosticFinding.query.order_by(TriageDiagnosticFinding.id.desc()).limit(50).all()
        prestages = TriagePreStageOrder.query.order_by(TriagePreStageOrder.id.desc()).limit(50).all()
        metrics = TriageOutcomeMetric.query.order_by(TriageOutcomeMetric.id.desc()).limit(50).all()
        diy_count = sum(1 for f in findings if f.verdict == 'DIY_SAFE_RESOLVED')
        avg_rating = (
            round(sum(m.customer_rating for m in metrics) / len(metrics), 2)
            if metrics
            else 0.0
        )
        return {
            'sessions': [s.to_dict() for s in sessions],
            'findings': [f.to_dict() for f in findings],
            'prestages': [p.to_dict() for p in prestages],
            'metrics': [m.to_dict() for m in metrics],
            'kpis': {
                'total_sessions': len(sessions),
                'diy_avoided_visits': diy_count,
                'staged_parts_orders': len(prestages),
                'avg_rating': avg_rating,
            },
        }
