"""
FixConnect - Service Capacity Forecasting & Technician Slot Scheduling Service
Implements double exponential smoothing (Holt-Winters simplified) to forecast
ward-level service demand spikes across Vijayawada, anticipating peak summer heatwaves.
"""

from datetime import datetime, date, timedelta
from typing import Dict, List, Any, Optional, Tuple


class ServiceCapacityForecaster:
    """
    Capacity Optimization & Workforce Scheduling Predictive Engine.
    Ensures adequate field coverage across all 35 VMC wards.
    """

    DEFAULT_DAILY_CAPACITY_PER_TECH = 4  # Average 4 jobs/day/tech (4 x 90 mins)

    def forecast_ward_demand(
        self,
        ward_id: str,
        historical_daily_bookings: List[int],
        alpha: float = 0.3,  # Level smoothing factor
        beta: float = 0.1,   # Trend smoothing factor
        forecast_days_ahead: int = 7
    ) -> Dict[str, Any]:
        """
        Runs Holt's linear exponential smoothing model:
        Level_t = alpha * Y_t + (1 - alpha) * (Level_{t-1} + Trend_{t-1})
        Trend_t = beta * (Level_t - Level_{t-1}) + (1 - beta) * Trend_{t-1}
        Forecast_{t+h} = Level_t + h * Trend_t
        """
        if not historical_daily_bookings:
            return {"ward_id": ward_id, "forecasted_daily_demand": 5, "required_technicians": 2}

        # Initialize
        level = historical_daily_bookings[0]
        trend = (historical_daily_bookings[-1] - historical_daily_bookings[0]) / max(1, len(historical_daily_bookings))

        for y in historical_daily_bookings:
            prev_level = level
            level = (alpha * y) + ((1.0 - alpha) * (prev_level + trend))
            trend = (beta * (level - prev_level)) + ((1.0 - beta) * trend)

        future_predictions = []
        for h in range(1, forecast_days_ahead + 1):
            pred = max(1, int(round(level + (h * trend))))
            future_predictions.append(pred)

        avg_forecast = sum(future_predictions) / len(future_predictions)
        required_techs = max(1, int(round(avg_forecast / float(self.DEFAULT_DAILY_CAPACITY_PER_TECH))))

        return {
            "ward_id": ward_id,
            "historical_sample_size": len(historical_daily_bookings),
            "forecasted_horizon_days": forecast_days_ahead,
            "daily_demand_forecast": future_predictions,
            "average_daily_demand": round(avg_forecast, 1),
            "recommended_technicians": required_techs,
            "recommended_active_technicians": required_techs,
            "capacity_status": "OPTIMAL_COVERAGE" if required_techs <= 6 else "HIGH_DEMAND_EXPANSION_NEEDED"
        }


# Global singleton instance
service_capacity_forecaster = ServiceCapacityForecaster()
