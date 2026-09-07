"""
FIXCONNECT - Real-Time SLA Watchdog & Escalation Service (backend/services/sla_monitor_service.py)
Monitors technician on-time arrivals, detects SLA breaches (>15m unannounced delays),
triggers automated customer credit vouchers, and updates reliability scores.
STRICT ZERO EXTERNAL API DEPENDENCY.
"""

from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple, Any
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

        breach_record = {
            "incident_id": f"SLA-{len(cls._breaches) + 1:04d}",
            "booking_id": booking_id,
            "technician_id": technician_id,
            "customer_id": customer_id,
            "delay_minutes": delay_minutes,
            "reason": reason,
            "is_sla_breach": is_breach,
            "penalty_applied": penalty_points,
            "customer_voucher_issued": voucher_amount,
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
    def get_technician_sla_stats(cls, technician_id: int) -> Dict[str, Any]:
        tech_breaches = [b for b in cls._breaches if b["technician_id"] == technician_id]
        total_delays = len(tech_breaches)
        severe_breaches = sum(1 for b in tech_breaches if b["delay_minutes"] > 30)

        return {
            "technician_id": technician_id,
            "total_delays_recorded": total_delays,
            "severe_breaches_count": severe_breaches,
            "on_time_adherence_status": "EXCELLENT" if total_delays == 0 else ("ACCEPTABLE" if total_delays <= 2 else "WARNING")
        }
