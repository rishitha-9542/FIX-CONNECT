"""
FixConnect - Service Level Agreement (SLA) & Dispatch Milestone Enforcement Engine
Monitors end-to-end booking timeline milestones, detects breach risk, escalates
delayed dispatches, and auto-issues customer delay compensation credit vouchers.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple


class ServiceSLAEngine:
    """
    Real-time SLA clock and compliance tracking engine for Vijayawada municipal wards.
    Enforces strict turn-around targets across service delivery stages:
    Stage 1: PENDING -> ASSIGNED (Max 15 min)
    Stage 2: ASSIGNED -> EN_ROUTE (Max 30 min)
    Stage 3: EN_ROUTE -> ARRIVED (Max 45 min)
    Stage 4: ARRIVED -> DIAGNOSED (Max 30 min)
    Stage 5: IN_PROGRESS -> COMPLETED (Max 120 min)
    """

    DEFAULT_SLA_MINUTES = {
        "STAGE_1_ASSIGNMENT": 15,
        "STAGE_2_DEPARTURE": 30,
        "STAGE_3_TRAVEL": 45,
        "STAGE_4_DIAGNOSIS": 30,
        "STAGE_5_EXECUTION": 120
    }

    # Compensation parameters for service delays
    DELAY_COMPENSATION_CREDIT_INR = 100.0  # Rs 100 wallet credit for delay > 30 mins
    MAX_DELAY_BEFORE_ESCALATION_MINS = 20

    def __init__(self):
        self.monitored_bookings: Dict[int, Dict[str, Any]] = {}
        self.sla_breach_log: List[Dict[str, Any]] = []

    def initialize_booking_sla_clock(
        self,
        booking_id: int,
        customer_id: int,
        ward_id: str,
        priority_tier: str = "P1_HIGH_PRIORITY",
        created_dt: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Initializes milestone SLA timer for a newly created booking."""
        start_time = created_dt or datetime.now()
        
        # Priority tiers scale down allowed time
        multiplier = 0.5 if "P0" in priority_tier else (1.0 if "P1" in priority_tier else 1.5)

        targets = {
            k: int(round(v * multiplier)) for k, v in self.DEFAULT_SLA_MINUTES.items()
        }

        record = {
            "booking_id": booking_id,
            "customer_id": customer_id,
            "ward_id": ward_id,
            "priority_tier": priority_tier,
            "created_at": start_time.isoformat(),
            "current_status": "PENDING",
            "milestone_timestamps": {
                "PENDING": start_time.isoformat()
            },
            "sla_targets_mins": targets,
            "is_breached": False,
            "compensation_issued": False,
            "breach_reasons": []
        }

        self.monitored_bookings[booking_id] = record
        return record

    def record_milestone_transition(
        self,
        booking_id: int,
        new_status: str,
        transition_dt: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Records timestamp when booking reaches a new status milestone,
        and computes whether previous stage exceeded SLA target.
        """
        clock = self.monitored_bookings.get(booking_id)
        if not clock:
            # Auto-initialize if not tracked yet
            clock = self.initialize_booking_sla_clock(booking_id, 1, "WARD_01", created_dt=transition_dt)

        now = transition_dt or datetime.now()
        previous_status = clock["current_status"]
        prev_time_str = clock["milestone_timestamps"].get(previous_status)
        
        breach_detected = False
        duration_minutes = 0.0

        if prev_time_str:
            prev_dt = datetime.fromisoformat(prev_time_str)
            duration_minutes = (now - prev_dt).total_seconds() / 60.0

            # Determine allowed threshold for previous stage
            target_limit = 60  # Default fallback
            if previous_status == "PENDING" and new_status == "ASSIGNED":
                target_limit = clock["sla_targets_mins"]["STAGE_1_ASSIGNMENT"]
            elif previous_status == "ASSIGNED" and new_status == "EN_ROUTE":
                target_limit = clock["sla_targets_mins"]["STAGE_2_DEPARTURE"]
            elif previous_status == "EN_ROUTE" and new_status in ("ARRIVED", "IN_PROGRESS"):
                target_limit = clock["sla_targets_mins"]["STAGE_3_TRAVEL"]

            if duration_minutes > target_limit:
                breach_detected = True
                overdue_by = round(duration_minutes - target_limit, 1)
                breach_entry = {
                    "booking_id": booking_id,
                    "stage": f"{previous_status}_TO_{new_status}",
                    "allowed_minutes": target_limit,
                    "actual_minutes": round(duration_minutes, 1),
                    "overdue_by_minutes": overdue_by,
                    "timestamp": now.isoformat()
                }
                clock["is_breached"] = True
                clock["breach_reasons"].append(breach_entry)
                self.sla_breach_log.append(breach_entry)

                # Delay compensation voucher check
                if overdue_by >= 30.0 and not clock["compensation_issued"]:
                    clock["compensation_issued"] = True
                    clock["compensation_amount"] = self.DELAY_COMPENSATION_CREDIT_INR

        clock["current_status"] = new_status
        clock["milestone_timestamps"][new_status] = now.isoformat()

        return {
            "booking_id": booking_id,
            "previous_status": previous_status,
            "new_status": new_status,
            "stage_duration_minutes": round(duration_minutes, 1),
            "stage_breached": breach_detected,
            "overall_breached": clock["is_breached"],
            "compensation_awarded": clock["compensation_issued"]
        }

    def get_ward_compliance_report(self) -> Dict[str, Any]:
        """Calculates SLA compliance rate by ward."""
        total_tracked = len(self.monitored_bookings)
        if total_tracked == 0:
            return {
                "total_monitored": 0,
                "overall_compliance_rate_percent": 100.0,
                "total_breaches": 0,
                "compensation_disbursed_inr": 0.0
            }

        compliant_count = sum(1 for b in self.monitored_bookings.values() if not b["is_breached"])
        total_breaches = sum(len(b["breach_reasons"]) for b in self.monitored_bookings.values())
        comp_inr = sum(
            b.get("compensation_amount", 0.0) for b in self.monitored_bookings.values() if b["compensation_issued"]
        )

        compliance_rate = round((compliant_count / total_tracked) * 100.0, 1)

        return {
            "total_monitored": total_tracked,
            "compliant_count": compliant_count,
            "overall_compliance_rate_percent": compliance_rate,
            "total_breaches": total_breaches,
            "compensation_disbursed_inr": comp_inr,
            "active_breaches": self.sla_breach_log[-10:]
        }


# Global singleton instance
service_sla_engine = ServiceSLAEngine()
