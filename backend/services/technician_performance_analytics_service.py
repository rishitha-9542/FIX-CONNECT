"""
FixConnect - Technician Performance Analytics & Monthly Incentive Calculator Service
Evaluates key performance indicators (KPIs):
- Mean Time To Repair (MTTR)
- On-Time Arrival Percentage (SLA < 45m)
- Net Promoter Score (NPS) Contribution
- First-Time-Fix-Rate (FTFR)
- Tiered Monthly Incentive Bonus Payouts.
"""

from typing import Dict, List, Any, Optional, Tuple


class TechnicianPerformanceAnalyticsService:
    """
    Field Workforce Analytics & Performance Incentive Calculation Engine.
    Rewards high-quality workmanship and penalizes repeated customer defects.
    """

    # Monthly Bonus Thresholds (Vijayawada operations)
    BONUS_TIERS = [
        {"min_jobs": 60, "min_ftfr": 0.96, "min_ontime": 0.95, "bonus_inr": 7500.0, "title": "Top Gun Diamond Bonus"},
        {"min_jobs": 40, "min_ftfr": 0.93, "min_ontime": 0.90, "bonus_inr": 4500.0, "title": "Gold Excellence Bonus"},
        {"min_jobs": 25, "min_ftfr": 0.90, "min_ontime": 0.85, "bonus_inr": 2000.0, "title": "Silver Consistency Bonus"}
    ]

    def compute_composite_kpi_score(
        self,
        technician_id: int,
        total_jobs_completed: int,
        jobs_on_time: int,
        first_time_fixes: int,
        total_job_duration_minutes: float,
        positive_reviews_count: int,
        negative_reviews_count: int
    ) -> Dict[str, Any]:
        """
        Calculates normalized composite scorecard (0-100 scale).
        """
        if total_jobs_completed <= 0:
            return {
                "technician_id": technician_id,
                "total_jobs": total_jobs_completed,
                "composite_score": 0.0,
                "on_time_pct": 100.0,
                "ftfr_pct": 100.0,
                "mttr_minutes": 0.0,
                "eligible_bonus_inr": 0.0
            }

        on_time_rate = jobs_on_time / float(total_jobs_completed)
        ftfr_rate = first_time_fixes / float(total_jobs_completed)
        mttr_mins = round(total_job_duration_minutes / float(total_jobs_completed), 1)

        # CSAT Ratio
        total_reviews = positive_reviews_count + negative_reviews_count
        csat_ratio = (positive_reviews_count / float(total_reviews)) if total_reviews > 0 else 0.95

        # Weights: FTFR (40%), On-Time (30%), CSAT (20%), Volume (10%)
        score = (ftfr_rate * 40.0) + (on_time_rate * 30.0) + (csat_ratio * 20.0) + (min(1.0, total_jobs_completed / 50.0) * 10.0)
        composite_score = round(min(100.0, score), 1)

        # Incentive bonus check
        awarded_bonus = 0.0
        bonus_title = "Standard Compensation"

        for b in self.BONUS_TIERS:
            if total_jobs_completed >= b["min_jobs"] and ftfr_rate >= b["min_ftfr"] and on_time_rate >= b["min_ontime"]:
                awarded_bonus = b["bonus_inr"]
                bonus_title = b["title"]
                break

        return {
            "technician_id": technician_id,
            "total_jobs": total_jobs_completed,
            "on_time_percentage": round(on_time_rate * 100.0, 1),
            "first_time_fix_percentage": round(ftfr_rate * 100.0, 1),
            "mean_time_to_repair_minutes": mttr_mins,
            "csat_satisfaction_percentage": round(csat_ratio * 100.0, 1),
            "composite_kpi_score": composite_score,
            "performance_rating": "EXEMPLARY" if composite_score >= 90 else ("GOOD" if composite_score >= 75 else "NEEDS_IMPROVEMENT"),
            "eligible_bonus_inr": awarded_bonus,
            "bonus_title": bonus_title
        }


# Global singleton instance
technician_performance_service = TechnicianPerformanceAnalyticsService()
