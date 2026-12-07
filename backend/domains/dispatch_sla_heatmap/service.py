"""
FIXCONNECT - Dispatch SLA Heatmap Service
"""

import uuid
from datetime import datetime, timezone

from backend.domains.dispatch_sla_heatmap.models import (
    DispatchLatencySample,
    MicroZoneSlaAlert,
    MicroZoneSlaBucket,
    ShiftReallocationOrder,
)
from backend.domains.dispatch_sla_heatmap.validators import (
    DispatchHeatmapError,
    classify_breach_level,
)
from backend.extensions import db


class DispatchSlaHeatmapService:
    @staticmethod
    def record_sample(pincode, hour_slot, booking_ref, dispatch_mins, sla_target_mins=20.0):
        pin = (pincode or '').strip()
        slot = (hour_slot or '').strip()
        bref = (booking_ref or '').strip()
        if len(pin) < 4 or not slot or not bref or dispatch_mins <= 0 or sla_target_mins <= 0:
            raise DispatchHeatmapError('Valid pincode, hour slot, booking_ref and positive timings required')

        bucket = MicroZoneSlaBucket.query.filter_by(pincode=pin, hour_slot=slot).first()
        if not bucket:
            bucket = MicroZoneSlaBucket(
                bucket_ref=f'DSHB-{uuid.uuid4().hex[:8].upper()}',
                pincode=pin[:12],
                hour_slot=slot[:16],
                avg_dispatch_mins=dispatch_mins,
                sla_target_mins=sla_target_mins,
                breach_level=classify_breach_level(dispatch_mins, sla_target_mins),
            )
            db.session.add(bucket)
            db.session.flush()

        sample = DispatchLatencySample(
            sample_ref=f'DSHS-{uuid.uuid4().hex[:8].upper()}',
            bucket_id=bucket.id,
            booking_ref=bref[:48],
            dispatch_mins=dispatch_mins,
        )
        db.session.add(sample)
        db.session.flush()

        samples = DispatchLatencySample.query.filter_by(bucket_id=bucket.id).all()
        avg_mins = round(sum(s.dispatch_mins for s in samples) / len(samples), 2)
        level = classify_breach_level(avg_mins, bucket.sla_target_mins)
        bucket.avg_dispatch_mins = avg_mins
        bucket.breach_level = level
        bucket.recorded_at = datetime.now(timezone.utc)

        alert = None
        if level == 'RED':
            alert = MicroZoneSlaAlert(
                alert_ref=f'DSHA-{uuid.uuid4().hex[:8].upper()}',
                bucket_id=bucket.id,
                pincode=bucket.pincode,
                severity='CRITICAL',
                message=f'Pincode {bucket.pincode} ({bucket.hour_slot}) avg dispatch {avg_mins}m > target {bucket.sla_target_mins}m',
            )
            db.session.add(alert)

        db.session.commit()
        return {
            'bucket': bucket.to_dict(),
            'sample': sample.to_dict(),
            'alert': alert.to_dict() if alert else None,
        }

    @staticmethod
    def reallocate_shift(alert_id, from_pincode, tech_count=2):
        alert = db.session.get(MicroZoneSlaAlert, alert_id)
        if not alert:
            raise DispatchHeatmapError('Micro-zone alert not found', status_code=404)
        src = (from_pincode or '').strip()
        if not src or tech_count < 1:
            raise DispatchHeatmapError('Valid source pincode and tech_count required')
        order = ShiftReallocationOrder(
            order_ref=f'DSHR-{uuid.uuid4().hex[:8].upper()}',
            alert_id=alert.id,
            from_pincode=src[:12],
            to_pincode=alert.pincode,
            tech_count=tech_count,
            status='DISPATCHED',
        )
        db.session.add(order)
        db.session.commit()
        return order.to_dict()

    @staticmethod
    def get_overview():
        buckets = MicroZoneSlaBucket.query.order_by(MicroZoneSlaBucket.id.desc()).all()
        alerts = MicroZoneSlaAlert.query.order_by(MicroZoneSlaAlert.id.desc()).limit(50).all()
        reallocs = ShiftReallocationOrder.query.order_by(ShiftReallocationOrder.id.desc()).limit(50).all()
        return {
            'buckets': [b.to_dict() for b in buckets],
            'alerts': [a.to_dict() for a in alerts],
            'reallocations': [r.to_dict() for r in reallocs],
        }
