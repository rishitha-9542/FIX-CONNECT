"""
FIXCONNECT - Real-Time SLA Watchdog & Escalation Service (backend/services/sla_monitor_service.py)
Monitors technician on-time arrivals, detects SLA breaches (>15m unannounced delays),
triggers automated customer credit vouchers, and updates reliability scores.
STRICT ZERO EXTERNAL API DEPENDENCY.
"""

from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple, Any
import uuid
from flask import has_app_context
from backend.extensions import db
from backend.models.ops_monitoring import SLAMonitorIncident
from backend.services.reliability_service import ReliabilityService
from backend.services.audit_service import AuditService, AuditCategory, AuditSeverity


class SlaBreachType:
    LATE_ARRIVAL_15M = "LATE_ARRIVAL_15M"
    LATE_ARRIVAL_30M = "LATE_ARRIVAL_30M"
    NO_SHOW_CONFIRMED = "NO_SHOW_CONFIRMED"
    ESTIMATE_SLA_BREACH = "ESTIMATE_SLA_BREACH"


class SlaMonitorService:
    """
    Automated SLA Watchdog Engine.
    Guarantees customer protection against technician delays and unnotified absences.
    """

    _breaches: List[Dict[str, Any]] = []

    @classmethod
    def record_delay(
        cls,
        booking_id: str,
        technician_id: int,
        customer_id: int,
        delay_minutes: int,
        reason: str = "Traffic congestion / extended previous repair"
    ) -> Dict[str, Any]:
        """
        Records an arrival delay.
        If delay > 15m, applies a 3-point penalty and issues ₹50 customer voucher.
        """
        is_breach = delay_minutes > 15
        penalty_points = 3 if is_breach else 0
        voucher_amount = 50.0 if is_breach else 0.0
        breach_type = (
            SlaBreachType.LATE_ARRIVAL_30M
            if delay_minutes > 30
            else (SlaBreachType.LATE_ARRIVAL_15M if is_breach else "ON_TIME_MINOR_DELAY")
        )

        if has_app_context():
            incident_id = f"SLA-{uuid.uuid4().hex[:8].upper()}"
            row = SLAMonitorIncident(
                id=incident_id,
                booking_id=str(booking_id),
                technician_id=int(technician_id),
                customer_id=int(customer_id),
                breach_type=breach_type,
                delay_minutes=int(delay_minutes),
                is_sla_breach=is_breach,
                penalty_applied=penalty_points,
                voucher_amount=voucher_amount,
                reason=reason,
                status='COMPENSATED' if is_breach else 'LOGGED',
            )
            db.session.add(row)
            db.session.commit()
            breach_record = row.to_dict()
        else:
            breach_record = {
                "incident_id": f"SLA-{len(cls._breaches) + 1:04d}",
                "booking_id": booking_id,
                "technician_id": technician_id,
                "customer_id": customer_id,
                "breach_type": breach_type,
                "delay_minutes": delay_minutes,
                "reason": reason,
                "is_sla_breach": is_breach,
                "penalty_applied": penalty_points,
                "customer_voucher_issued": voucher_amount,
                "status": 'COMPENSATED' if is_breach else 'LOGGED',
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            cls._breaches.append(breach_record)

        if is_breach:
            # Apply penalty points to technician reliability
            ReliabilityService.report_late_arrival(booking_id, delay_minutes, reason, technician_id=technician_id)

            # Log audit security event
            AuditService.log_event(
                action="SLA_BREACH_PENALTY_APPLIED",
                category=AuditCategory.TECHNICIAN_GOVERNANCE,
                resource_type="TECHNICIAN",
                resource_id=str(technician_id),
                details={
                    "booking_id": booking_id,
                    "delay_minutes": delay_minutes,
                    "penalty_points": penalty_points,
                    "voucher_inr": voucher_amount
                },
                severity=AuditSeverity.WARNING
            )

        return breach_record

    @classmethod
    def list_incidents(cls, only_breaches: bool = False, limit: int = 50) -> Dict[str, Any]:
        """Returns SLA watchdog incidents and aggregated compliance summary."""
        if has_app_context():
            query = SLAMonitorIncident.query
            if only_breaches:
                query = query.filter_by(is_sla_breach=True)
            rows = query.order_by(SLAMonitorIncident.created_at.desc()).limit(limit).all()
            all_rows = SLAMonitorIncident.query.all()
            breach_count = sum(1 for r in all_rows if r.is_sla_breach)
            open_alerts = sum(1 for r in all_rows if r.is_sla_breach and r.status != 'RESOLVED')
            disbursed = round(sum(float(r.voucher_amount or 0.0) for r in all_rows), 2)
            compliance = round(((len(all_rows) - breach_count) / len(all_rows)) * 100.0, 1) if all_rows else 100.0
            avg_delay = round(sum(r.delay_minutes for r in all_rows) / len(all_rows), 1) if all_rows else 0.0
            return {
                "summary": {
                    "total_incidents": len(all_rows),
                    "breach_count": breach_count,
                    "open_alerts": open_alerts,
                    "compliance_rate_percent": compliance,
                    "avg_recorded_delay_mins": avg_delay,
                    "credits_disbursed_inr": disbursed,
                },
                "incidents": [r.to_dict() for r in rows],
            }

        items = [b for b in cls._breaches if (not only_breaches or b["is_sla_breach"])][-limit:]
        breach_count = sum(1 for b in cls._breaches if b["is_sla_breach"])
        return {
            "summary": {
                "total_incidents": len(cls._breaches),
                "breach_count": breach_count,
                "open_alerts": breach_count,
                "compliance_rate_percent": 100.0 if not cls._breaches else round(((len(cls._breaches) - breach_count) / len(cls._breaches)) * 100.0, 1),
                "avg_recorded_delay_mins": 0.0,
                "credits_disbursed_inr": sum(b.get("customer_voucher_issued", 0.0) for b in cls._breaches),
            },
            "incidents": list(reversed(items)),
        }

    @classmethod
    def resolve_incident(cls, incident_id: str) -> Tuple[bool, Any]:
        """Marks an SLA alert incident as resolved."""
        if not has_app_context():
            return False, "Application context required"
        row = db.session.get(SLAMonitorIncident, incident_id)
        if not row:
            return False, f"SLA incident '{incident_id}' not found"
        row.status = 'RESOLVED'
        db.session.commit()
        return True, row.to_dict()

    @classmethod
    def get_technician_sla_stats(cls, technician_id: int) -> Dict[str, Any]:
        if has_app_context():
            tech_breaches = [r.to_dict() for r in SLAMonitorIncident.query.filter_by(technician_id=technician_id).all()]
        else:
            tech_breaches = [b for b in cls._breaches if b["technician_id"] == technician_id]
        total_delays = len(tech_breaches)
        severe_breaches = sum(1 for b in tech_breaches if b["delay_minutes"] > 30)

        return {
            "technician_id": technician_id,
            "total_delays_recorded": total_delays,
            "severe_breaches_count": severe_breaches,
            "on_time_adherence_status": "EXCELLENT" if total_delays == 0 else ("ACCEPTABLE" if total_delays <= 2 else "WARNING")
        }
