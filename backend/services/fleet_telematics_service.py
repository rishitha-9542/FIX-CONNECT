"""
FixConnect - Technician Fleet Telematics & Travel Allowance (TA/DA) Service
Monitors field technician vehicle GPS tracks, two-wheeler mileage allowances
(standardized at Rs. 3.50/km in Vijayawada), railway crossing idle time deductions,
and city speed limit compliance guardrails across NTR District.
"""

from datetime import datetime, date, timedelta
from typing import Dict, List, Any, Optional, Tuple


class FleetTelematicsService:
    """
    Field mobility tracking and statutory Travel Allowance (TA/DA) disbursement engine.
    Calculates fuel reimbursements, detects transit delays at Vijayawada railway gates,
    and logs safety speed compliance.
    """

    # Fuel reimbursement standard rate for two-wheelers (Honda Activa / Bajaj Pulsar / TVS Jupiter)
    FUEL_ALLOWANCE_PER_KM_INR = 3.50
    DAILY_MEAL_ALLOWANCE_INR = 150.0  # Eligible if active duty > 6 hours

    # Vijayawada Railway Level Crossings notorious for 15-25 min train delays
    RAILWAY_CROSSINGS = {
        "RC_MADHURANAGAR": {"name": "Madhuranagar Level Crossing Gate 4", "lat": 16.5290, "lon": 80.6410},
        "RC_GUNADALA": {"name": "Gunadala Level Crossing Gate 12", "lat": 16.5185, "lon": 80.6650},
        "RC_SINGH_NAGAR": {"name": "Singh Nagar Railway Crossing", "lat": 16.5412, "lon": 80.6425}
    }

    SPEED_LIMITS_KMH = {
        "RESIDENTIAL_WARD": 40.0,
        "COMMERCIAL_CORRIDOR": 45.0,
        "HIGHWAY_BANDAR_ROAD": 65.0
    }

    def __init__(self):
        # In-memory daily trip logs keyed by date_str -> technician_id -> list of trips
        self.daily_odometer_logs: Dict[str, Dict[int, List[Dict[str, Any]]]] = {}
        self.allowance_disbursements: List[Dict[str, Any]] = []

    def record_trip_segment(
        self,
        technician_id: int,
        booking_id: int,
        start_ward: str,
        end_ward: str,
        odometer_start_km: float,
        odometer_end_km: float,
        duration_minutes: float,
        max_speed_recorded_kmh: float,
        crossed_railway_gate: Optional[str] = None,
        gate_wait_minutes: float = 0.0,
        trip_date: Optional[date] = None
    ) -> Dict[str, Any]:
        """
        Records a completed field trip leg between customer visits or warehouse pickups.
        """
        today_str = str(trip_date or date.today())
        distance_km = round(max(0.0, odometer_end_km - odometer_start_km), 2)

        # Speed limit violation check
        speed_limit = self.SPEED_LIMITS_KMH["COMMERCIAL_CORRIDOR"]
        is_speeding = max_speed_recorded_kmh > (speed_limit + 10.0)

        # Calculate fuel cost
        fuel_cost = round(distance_km * self.FUEL_ALLOWANCE_PER_KM_INR, 2)

        trip_entry = {
            "technician_id": technician_id,
            "booking_id": booking_id,
            "start_ward": start_ward,
            "end_ward": end_ward,
            "distance_km": distance_km,
            "duration_minutes": duration_minutes,
            "max_speed_kmh": max_speed_recorded_kmh,
            "speeding_violation": is_speeding,
            "railway_crossing": crossed_railway_gate,
            "railway_delay_minutes": gate_wait_minutes,
            "fuel_allowance_inr": fuel_cost,
            "recorded_at": datetime.now().isoformat()
        }

        if today_str not in self.daily_odometer_logs:
            self.daily_odometer_logs[today_str] = {}
        if technician_id not in self.daily_odometer_logs[today_str]:
            self.daily_odometer_logs[today_str][technician_id] = []

        self.daily_odometer_logs[today_str][technician_id].append(trip_entry)
        return trip_entry

    def compute_daily_ta_da_settlement(
        self,
        technician_id: int,
        target_date: Optional[date] = None,
        duty_hours: float = 8.0
    ) -> Dict[str, Any]:
        """
        Calculates end-of-day Travel Allowance & Daily Allowance (TA/DA) settlement.
        Formula: (Total Odometer KM * Rs. 3.50/km) + Meal Allowance (if duty > 6h)
        """
        date_str = str(target_date or date.today())
        tech_trips = self.daily_odometer_logs.get(date_str, {}).get(technician_id, [])

        total_distance = sum(t["distance_km"] for t in tech_trips)
        total_fuel = round(total_distance * self.FUEL_ALLOWANCE_PER_KM_INR, 2)
        total_train_delay = sum(t.get("railway_delay_minutes", 0.0) for t in tech_trips)

        meal_allowance = self.DAILY_MEAL_ALLOWANCE_INR if duty_hours >= 6.0 else 0.0
        net_payout = round(total_fuel + meal_allowance, 2)

        settlement = {
            "settlement_id": f"TA-{date_str}-{technician_id}",
            "technician_id": technician_id,
            "settlement_date": date_str,
            "total_trips_logged": len(tech_trips),
            "total_kilometers": round(total_distance, 2),
            "rate_per_km": self.FUEL_ALLOWANCE_PER_KM_INR,
            "fuel_reimbursement_inr": total_fuel,
            "meal_allowance_inr": meal_allowance,
            "duty_hours": duty_hours,
            "total_railway_delay_minutes": round(total_train_delay, 1),
            "net_payable_amount_inr": net_payout,
            "status": "APPROVED_FOR_DISBURSEMENT"
        }

        self.allowance_disbursements.append(settlement)
        return settlement


# Global singleton instance
fleet_telematics_service = FleetTelematicsService()
