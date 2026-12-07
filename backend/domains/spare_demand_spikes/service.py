"""
FIXCONNECT - Spare Demand Spikes Business Service
"""

import uuid

from backend.domains.spare_demand_spikes.models import (
    EmergencyReplenishTrigger,
    RegionalWeatherSignal,
    SpareBufferOverride,
    SpikeStockoutSaveLog,
)
from backend.domains.spare_demand_spikes.validators import (
    VALID_CONDITIONS,
    DemandSpikeError,
    compute_boosted_buffer,
)
from backend.extensions import db


class SpareDemandSpikeService:

    @staticmethod
    def get_overview() -> dict:
        signals = RegionalWeatherSignal.query.order_by(RegionalWeatherSignal.id.desc()).all()
        overrides = SpareBufferOverride.query.order_by(SpareBufferOverride.id.desc()).limit(50).all()
        pos = EmergencyReplenishTrigger.query.order_by(EmergencyReplenishTrigger.id.desc()).limit(50).all()
        saves = SpikeStockoutSaveLog.query.order_by(SpikeStockoutSaveLog.id.desc()).limit(50).all()
        return {
            'kpis': {
                'active_weather_signals': sum(1 for s in signals if s.is_active),
                'buffer_overrides': len(overrides),
                'emergency_pos': len(pos),
                'bookings_protected': sum(s.bookings_protected for s in saves),
            },
            'signals': [s.to_dict() for s in signals],
            'overrides': [o.to_dict() for o in overrides],
            'emergency_pos': [p.to_dict() for p in pos],
        }

    @staticmethod
    def publish_signal(city_code: str, condition_type: str, severity_multiplier: float) -> dict:
        city = str(city_code or '').upper().strip()
        cond = str(condition_type or '').upper().strip()
        mult = float(severity_multiplier)
        if not city or cond not in VALID_CONDITIONS or not (1.1 <= mult <= 4.0):
            raise DemandSpikeError("Valid city_code, condition_type, and multiplier in [1.1, 4.0] required", 400)
        sig = RegionalWeatherSignal(
            signal_ref=f"WTH-{uuid.uuid4().hex[:8].upper()}",
            city_code=city[:24],
            condition_type=cond,
            severity_multiplier=round(mult, 2),
            is_active=True,
        )
        db.session.add(sig)
        db.session.commit()
        return sig.to_dict()

    @staticmethod
    def apply_buffer_override(signal_id: int, sku_code: str, base_buffer_qty: int, current_stock_qty: int, unit_cost_inr: float) -> dict:
        sig = db.session.get(RegionalWeatherSignal, signal_id)
        if not sig or not sig.is_active:
            raise DemandSpikeError("Active weather spike signal not found", 404)
        sku = str(sku_code or '').upper().strip()
        if not sku or base_buffer_qty <= 0:
            raise DemandSpikeError("sku_code and positive base_buffer_qty required", 400)
        boosted = compute_boosted_buffer(base_buffer_qty, sig.severity_multiplier)
        ovr = SpareBufferOverride(
            override_ref=f"OVR-{uuid.uuid4().hex[:10].upper()}",
            signal_id=sig.id,
            sku_code=sku[:40],
            base_buffer_qty=int(base_buffer_qty),
            boosted_buffer_qty=boosted,
        )
        db.session.add(ovr)
        db.session.flush()

        po_dict = None
        deficit = boosted - int(current_stock_qty)
        if deficit > 0:
            po = EmergencyReplenishTrigger(
                trigger_ref=f"EPO-{uuid.uuid4().hex[:10].upper()}",
                override_id=ovr.id,
                sku_code=ovr.sku_code,
                qty_ordered=deficit,
                estimated_cost_inr=round(float(deficit) * float(unit_cost_inr), 2),
                status='TRIGGERED',
            )
            db.session.add(po)
            db.session.flush()
            po_dict = po.to_dict()
            db.session.add(SpikeStockoutSaveLog(
                save_ref=f"SAV-{uuid.uuid4().hex[:10].upper()}",
                city_code=sig.city_code,
                sku_code=ovr.sku_code,
                bookings_protected=deficit,
            ))

        db.session.commit()
        return {'override': ovr.to_dict(), 'emergency_po': po_dict}
