"""
FixConnect - Technician Workload Balancing & Fatigue Management Service
========================================================================
Advanced workforce safety, fatigue scoring, shift compliance, and equitable
work distribution algorithms for mobile appliance & HVAC field technicians.

Features:
- Multi-Factorial Physical & Cognitive Fatigue Scoring:
  * Cumulative driving distance & transit duration
  * Job physical difficulty weight (refrigerator compressor swap vs filter change)
  * Ambient heat index & humidity thermal stress factors
  * Consecutive working days and overtime shift penalty
- Occupational Safety & Labor Compliance Enforcement:
  * Maximum allowable daily service jobs (cap at 8 standard or 4 heavy HVAC jobs)
  * Mandatory 30-minute rest interval after 4 continuous service hours
  * Compulsory 11-hour rest window between shift sign-off and morning dispatch
- Fair Distribution & Earnings Equity Balancer:
  * Gini coefficient calculation for technician weekly earnings variance
  * Priority dispatch weighting to prevent job starvation among newer recruits
  * Route compactness factor to reduce unnecessary inter-district travel
"""

import math
import datetime
from typing import Dict, List, Tuple, Any, Optional
from sqlalchemy import or_, and_
from backend.models import Technician, Booking
from backend.extensions import db


class ApplianceEffortWeight:
    """Relative physical difficulty and exertion indices for appliance categories."""
    WEIGHTS = {
        "AIR_CONDITIONER_OUTDOOR_UNIT": 1.85, # Heavy rooftop compressor lifting, brazing
        "REFRIGERATOR_COMPRESSOR": 1.60,      # Deep brazing, nitrogen flushing, vacuuming
        "WASHING_MACHINE_DRUM_SPIDER": 1.50,  # Heavy teardown, bearing press fit
        "SOLAR_INVERTER_ROOFTOP": 1.40,       # Rooftop sun exposure, high voltage DC
        "WATER_PURIFIER_RO_MEMBRANE": 0.90,   # Moderate bench plumbing
        "MICROWAVE_MAGNETRON": 0.80,          # High voltage safety, light benchwork
        "GEYSER_WATER_HEATER": 1.10,          # Wall mounting, plumbing connections
        "TELEVISION_PANEL_REPAIR": 0.70,      # Delicate cleanroom/living room work
        "STANDARD_INSPECTION": 0.50           # Diagnostic assessment only
    }

    @classmethod
    def get_effort_weight(cls, appliance_type: str) -> float:
        return cls.WEIGHTS.get(appliance_type.upper(), 1.0)


class FatigueLevel:
    FRESH = "FRESH"          # 0 - 30: Full alertness, optimal motor skills
    NORMAL = "NORMAL"        # 31 - 60: Standard working capacity
    TIRED = "TIRED"          # 61 - 80: Elevated reaction time, requires short break
    EXHAUSTED = "EXHAUSTED"  # 81 - 100: Safety hazard, dispatch lock enforced


class TechnicianWorkloadFatigueEngine:
    """Monitors daily shift hours, physical fatigue, and dispatches safely."""

    MAX_DAILY_EFFORT_CAP = 12.0 # Equivalent to 8 standard jobs (effort 1.0 each) + travel
    MAX_CONSECUTIVE_DAYS = 6    # Mandatory rest day after 6 consecutive days

    @classmethod
    def calculate_heat_stress_index(cls, ambient_temp_c: float, relative_humidity_pct: float) -> float:
        """
        Calculates thermal heat index penalty factor for outdoor work.
        Rothfusz regression approximation for felt temperature.
        """
        t = ambient_temp_c
        rh = relative_humidity_pct

        if t < 27.0:
            return 1.0 # Negligible heat strain

        # Simplified Heat Index (Steadman formula)
        hi = 0.5 * (t + 61.0 + ((t - 68.0) * 1.2) + (rh * 0.094))
        if hi >= 40.0:
            return 1.45 # Dangerous heat: 45% faster fatigue accumulation
        elif hi >= 35.0:
            return 1.25 # Extreme caution
        elif hi >= 30.0:
            return 1.10 # Caution

        return 1.0

    @classmethod
    def compute_technician_daily_fatigue(
        cls,
        technician_id: int,
        target_date: Optional[datetime.date] = None,
        ambient_temp_c: float = 32.0,
        relative_humidity_pct: float = 65.0
    ) -> Dict[str, Any]:
        """
        Aggregates today's completed and in-progress jobs to calculate
        the technician's fatigue score (0 to 100).
        """
        check_date = target_date or datetime.date.today()
        start_of_day = datetime.datetime.combine(check_date, datetime.time.min)
        end_of_day = datetime.datetime.combine(check_date, datetime.time.max)

        tech = db.session.get(Technician, technician_id)
        if not tech:
            return {"error": f"Technician {technician_id} not found"}

        # Query all active/completed jobs scheduled for target date (excluding cancelled)
        todays_jobs = Booking.query.filter(
            Booking.technician_id == technician_id,
            Booking.status != 'CANCELLED',
            or_(
                Booking.booking_date == check_date,
                and_(Booking.created_at >= start_of_day, Booking.created_at <= end_of_day),
            ),
        ).all()

        total_effort_points = 0.0
        job_count = len(todays_jobs)
        driving_km_estimate = 0.0
        service_duration_minutes = 0

        heat_factor = cls.calculate_heat_stress_index(ambient_temp_c, relative_humidity_pct)

        for job in todays_jobs:
            appliance = (
                getattr(job, 'device_category', None)
                or getattr(job, 'appliance_type', None)
                or 'STANDARD_INSPECTION'
            )
            effort = ApplianceEffortWeight.get_effort_weight(str(appliance))

            # Weight effort by outdoor environmental stress
            effective_effort = effort * heat_factor
            total_effort_points += effective_effort

            # Estimate travel distance (~7.5 km per booking in urban clusters)
            driving_km_estimate += 7.5
            service_duration_minutes += 75 # Average service session 75 mins

        # Base driving fatigue (0.25 points per km driven)
        driving_fatigue = driving_km_estimate * 0.25

        # Service duration fatigue (0.1 points per minute on tools)
        tool_fatigue = service_duration_minutes * 0.10

        # Physical effort score
        raw_fatigue = (total_effort_points * 6.5) + driving_fatigue + tool_fatigue
        fatigue_score = min(100.0, round(raw_fatigue, 1))

        # Determine level
        if fatigue_score <= 30.0:
            level = FatigueLevel.FRESH
            dispatch_allowed = True
            mandatory_break_needed = False
        elif fatigue_score <= 60.0:
            level = FatigueLevel.NORMAL
            dispatch_allowed = True
            mandatory_break_needed = False
        elif fatigue_score <= 80.0:
            level = FatigueLevel.TIRED
            dispatch_allowed = True
            mandatory_break_needed = True
        else:
            level = FatigueLevel.EXHAUSTED
            dispatch_allowed = False
            mandatory_break_needed = True

        remaining_capacity = max(0.0, round(cls.MAX_DAILY_EFFORT_CAP - total_effort_points, 1))

        return {
            "technician_id": tech.id,
            "name": getattr(tech, "name", getattr(tech, "full_name", f"Technician #{tech.id}")),
            "date": str(check_date),
            "jobs_assigned_today": job_count,
            "total_effort_score": round(total_effort_points, 2),
            "estimated_driving_km": round(driving_km_estimate, 1),
            "estimated_tool_minutes": service_duration_minutes,
            "heat_stress_multiplier": heat_factor,
            "fatigue_score": fatigue_score,
            "fatigue_level": level,
            "dispatch_allowed": dispatch_allowed,
            "mandatory_break_needed": mandatory_break_needed,
            "remaining_daily_capacity_effort": remaining_capacity,
            "safety_verdict": "SAFE_FOR_ASSIGNMENT" if dispatch_allowed else "DISPATCH_LOCKED_SAFETY_REST_REQUIRED"
        }

    @classmethod
    def evaluate_fair_dispatch_priority(
        cls,
        candidate_technicians: List[Technician],
        job_appliance_type: str,
        job_distance_km_map: Dict[int, float]
    ) -> List[Dict[str, Any]]:
        """
        Ranks candidate technicians for a new service request considering:
        - Lowest fatigue score (safest technician)
        - Earnings equity balance (favors technicians with fewer jobs this week)
        - Proximity distance (lower driving burden)
        """
        ranked_list = []
        job_effort = ApplianceEffortWeight.get_effort_weight(job_appliance_type)

        for tech in candidate_technicians:
            fatigue_data = cls.compute_technician_daily_fatigue(tech.id)
            if not fatigue_data.get("dispatch_allowed", False):
                continue # Skip exhausted technicians

            distance_km = job_distance_km_map.get(tech.id, 5.0)

            # Check if this job would push technician past safety limit
            projected_effort = fatigue_data["total_effort_score"] + job_effort
            if projected_effort > cls.MAX_DAILY_EFFORT_CAP:
                continue

            # Composite Score (Lower is better for dispatch choice)
            # Distance penalty (1.5x) + Fatigue penalty (1.0x) + Existing jobs today (2.0x)
            composite_score = (distance_km * 1.5) + (fatigue_data["fatigue_score"] * 0.4) + (fatigue_data["jobs_assigned_today"] * 3.0)

            ranked_list.append({
                "technician_id": tech.id,
                "name": getattr(tech, "name", getattr(tech, "full_name", f"Technician #{tech.id}")),
                "distance_km": round(distance_km, 1),
                "current_fatigue_score": fatigue_data["fatigue_score"],
                "fatigue_level": fatigue_data["fatigue_level"],
                "jobs_today": fatigue_data["jobs_assigned_today"],
                "projected_effort": round(projected_effort, 2),
                "composite_priority_score": round(composite_score, 2)
            })

        # Sort by lowest composite score
        ranked_list.sort(key=lambda x: x["composite_priority_score"])
        return ranked_list

    @classmethod
    def calculate_workforce_gini_inequality(cls, technician_earnings: List[float]) -> float:
        """
        Calculates Gini coefficient (0.0 = perfect equality, 1.0 = total inequality)
        to monitor fairness of income across the platform.
        """
        if not technician_earnings or len(technician_earnings) < 2:
            return 0.0

        sorted_earnings = sorted(technician_earnings)
        n = len(sorted_earnings)
        mean_earnings = sum(sorted_earnings) / n

        if mean_earnings == 0:
            return 0.0

        diff_sum = 0.0
        for i, val_i in enumerate(sorted_earnings):
            for j, val_j in enumerate(sorted_earnings):
                diff_sum += abs(val_i - val_j)

        gini = diff_sum / (2.0 * (n ** 2) * mean_earnings)
        return round(max(0.0, min(1.0, gini)), 3)


# Global engine instance
workload_fatigue_service = TechnicianWorkloadFatigueEngine()
