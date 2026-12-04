"""
FIXCONNECT - Spare Parts Demand Forecasting, Wilson EOQ & ABC-XYZ Engine
Reuses backend.services.parts_procurement_service.parts_procurement_service
for safety stock, reorder point, Z-score lookup, and seasonal monthly curves.
"""

from decimal import Decimal, ROUND_HALF_UP
import math
from typing import Any, Dict, List, Sequence, Tuple

from backend.domains.demand_forecasting.validators import DemandForecastError
from backend.services.parts_procurement_service import parts_procurement_service


# Policy matrix guidance keyed by ABC-XYZ segment (AX..CZ)
ABC_XYZ_POLICIES: Dict[str, Dict[str, Any]] = {
    'AX': {
        'strategy': 'Automated JIT Replenishment',
        'review_cadence': 'DAILY',
        'recommended_service_level': 0.99,
        'description': 'High annual spend with steady demand; tight automated EOQ triggers.',
    },
    'AY': {
        'strategy': 'Dynamic Seasonal Safety Buffer',
        'review_cadence': 'WEEKLY',
        'recommended_service_level': 0.98,
        'description': 'High annual spend with seasonal swings; adjust safety cover before peak months.',
    },
    'AZ': {
        'strategy': 'Make-to-Order / Vendor Consignment',
        'review_cadence': 'WEEKLY',
        'recommended_service_level': 0.95,
        'description': 'High-cost erratic parts; mitigate obsolescence via vendor SLA agreements.',
    },
    'BX': {
        'strategy': 'Standard EOQ Auto-Reorder',
        'review_cadence': 'BIWEEKLY',
        'recommended_service_level': 0.95,
        'description': 'Moderate spend and predictable usage; standard Wilson EOQ cycle.',
    },
    'BY': {
        'strategy': 'Seasonal Reorder Point Review',
        'review_cadence': 'BIWEEKLY',
        'recommended_service_level': 0.95,
        'description': 'Moderate spend with seasonal variability; review ROP ahead of surges.',
    },
    'BZ': {
        'strategy': 'Min-Max Periodic Review',
        'review_cadence': 'MONTHLY',
        'recommended_service_level': 0.90,
        'description': 'Moderate spend with sporadic consumption; keep conservative buffer.',
    },
    'CX': {
        'strategy': 'Bulk Low-Touch Replenishment',
        'review_cadence': 'MONTHLY',
        'recommended_service_level': 0.95,
        'description': 'Low unit value with steady consumption; batch order to minimize PO overhead.',
    },
    'CY': {
        'strategy': 'Quarterly Seasonal Stocking',
        'review_cadence': 'QUARTERLY',
        'recommended_service_level': 0.90,
        'description': 'Low value with seasonal fluctuation; stock prior to seasonal window.',
    },
    'CZ': {
        'strategy': 'Order-on-Demand',
        'review_cadence': 'ON_DEMAND',
        'recommended_service_level': 0.90,
        'description': 'Low value erratic spare; procure only upon confirmed work-order trigger.',
    },
}


def compute_safety_stock_and_rop(
    *,
    avg_daily_demand: float,
    demand_std_dev: float,
    lead_time_days: float,
    lead_time_std_dev: float = 0.0,
    service_level: float = 0.95,
) -> Dict[str, Any]:
    """Delegate Z-score, safety stock, and ROP computation to parts_procurement_service."""
    return parts_procurement_service.calculate_safety_stock_and_reorder_point(
        average_daily_demand=avg_daily_demand,
        demand_std_dev=demand_std_dev,
        lead_time_days=lead_time_days,
        lead_time_std_dev=lead_time_std_dev,
        service_level=service_level,
    )


def compute_wilson_eoq(
    *,
    avg_daily_demand: float,
    ordering_cost: Decimal,
    unit_cost: Decimal,
    holding_rate_pct: Decimal,
) -> int:
    """
    Wilson Economic Order Quantity:
        EOQ = sqrt((2 * D * S) / H)
    where:
        D = avg_daily_demand * 365
        S = ordering_cost per purchase order
        H = unit_cost * (holding_rate_pct / 100)
    """
    annual_demand = Decimal(str(avg_daily_demand)) * Decimal('365')
    holding_cost_per_unit = unit_cost * (holding_rate_pct / Decimal('100'))
    if annual_demand <= Decimal('0') or ordering_cost <= Decimal('0') or holding_cost_per_unit <= Decimal('0'):
        raise DemandForecastError("EOQ inputs (demand, ordering_cost, unit_cost, holding_rate_pct) must be positive")

    numerator = 2.0 * float(annual_demand) * float(ordering_cost)
    denominator = float(holding_cost_per_unit)
    eoq = math.sqrt(numerator / denominator)
    return max(1, math.ceil(eoq))


def compute_annual_usage_value(avg_daily_demand: float, unit_cost: Decimal) -> Decimal:
    """Annual consumption value = D_annual * unit_cost."""
    annual_demand = Decimal(str(avg_daily_demand)) * Decimal('365')
    return (annual_demand * unit_cost).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def classify_abc_single(annual_usage_value: Decimal) -> str:
    """Threshold-based ABC classification for individual SKU creation."""
    if annual_usage_value >= Decimal('100000.00'):
        return 'A'
    if annual_usage_value >= Decimal('25000.00'):
        return 'B'
    return 'C'


def classify_abc_portfolio(items: Sequence[Tuple[int, Decimal]]) -> Dict[int, str]:
    """
    Pareto cumulative consumption classification across a portfolio of profiles:
    - Top 80% cumulative annual usage value -> A
    - Next 15% (80% to 95%) -> B
    - Remaining tail (> 95%) -> C
    """
    if not items:
        return {}

    sorted_items = sorted(items, key=lambda pair: pair[1], reverse=True)
    total_value = sum((val for _, val in sorted_items), Decimal('0.00'))
    if total_value <= Decimal('0.00'):
        return {item_id: 'C' for item_id, _ in sorted_items}

    classifications: Dict[int, str] = {}
    running_value = Decimal('0.00')
    for item_id, val in sorted_items:
        prior_share = running_value / total_value
        if prior_share < Decimal('0.80'):
            classifications[item_id] = 'A'
        elif prior_share < Decimal('0.95'):
            classifications[item_id] = 'B'
        else:
            classifications[item_id] = 'C'
        running_value += val
    return classifications


def classify_xyz(avg_daily_demand: float, demand_std_dev: float) -> Tuple[str, float]:
    """
    XYZ variability classification using Coefficient of Variation (CV = sigma / mu):
    - CV <= 0.25 -> X (stable demand)
    - 0.25 < CV <= 0.50 -> Y (moderate / seasonal variability)
    - CV > 0.50 -> Z (erratic demand)
    """
    if avg_daily_demand <= 0.0:
        return 'Z', 999.0
    cv = round(float(demand_std_dev) / float(avg_daily_demand), 4)
    if cv <= 0.25:
        return 'X', cv
    if cv <= 0.50:
        return 'Y', cv
    return 'Z', cv


def get_abc_xyz_policy(abc_class: str, xyz_class: str) -> Dict[str, Any]:
    key = f"{abc_class}{xyz_class}".upper()
    return ABC_XYZ_POLICIES.get(key, ABC_XYZ_POLICIES['CZ'])


def compute_seasonal_forecast(
    *,
    seasonal_category: str,
    avg_daily_demand: float,
    safety_stock_units: int,
    lead_time_days: float,
    horizon_months: int = 12,
) -> List[Dict[str, Any]]:
    """
    Generate seasonal monthly demand projections via parts_procurement_service
    and compute recommended stock cover days per month.
    """
    base_monthly_demand = float(avg_daily_demand) * 30.0
    monthly_curve = parts_procurement_service.forecast_seasonal_monthly_demand(
        category=seasonal_category,
        base_monthly_demand=base_monthly_demand,
    )

    enriched: List[Dict[str, Any]] = []
    for row in monthly_curve[:horizon_months]:
        projected_units = int(row['projected_demand_units'])
        daily_projected = max(0.1, projected_units / 30.0)
        cover_days = round(
            min(365.0, float(lead_time_days) + (float(safety_stock_units) / daily_projected)),
            1,
        )
        enriched.append({
            'forecast_month_num': int(row['month_number']),
            'month_name': row['month_name'],
            'seasonal_index': float(row['seasonal_index']),
            'projected_monthly_units': projected_units,
            'demand_intensity': row['demand_intensity'],
            'recommended_stock_cover_days': cover_days,
        })
    return enriched


def evaluate_replenishment_urgency(
    *,
    current_on_hand: int,
    safety_stock_units: int,
    reorder_point_units: int,
    eoq_units: int,
    avg_daily_demand: float,
    lead_time_days: float,
    unit_cost: Decimal,
    abc_class: str = 'B',
) -> Dict[str, Any]:
    """
    Score replenishment urgency (0..100), determine urgency tier, and compute EOQ-aligned order quantity.
    """
    days_of_cover = (
        round(float(current_on_hand) / float(avg_daily_demand), 1)
        if avg_daily_demand > 0
        else 999.0
    )

    if (
        current_on_hand <= 0
        or current_on_hand <= safety_stock_units
        or (lead_time_days > 0 and days_of_cover < float(lead_time_days) * 0.5)
    ):
        urgency = 'CRITICAL_STOCKOUT_RISK'
    elif current_on_hand <= reorder_point_units:
        urgency = 'REORDER_NOW'
    else:
        urgency = 'PLANNED'

    rop_denom = max(1, int(reorder_point_units))
    if current_on_hand <= reorder_point_units:
        deficit_ratio = (reorder_point_units - current_on_hand) / rop_denom
        score = 20 + min(55, int(round(deficit_ratio * 40)))
    else:
        buffer_ratio = (current_on_hand - reorder_point_units) / rop_denom
        score = max(0, int(round(15 - buffer_ratio * 30)))

    if current_on_hand <= safety_stock_units:
        score += 25
    if current_on_hand <= 0:
        score += 10
    score += {'A': 10, 'B': 5, 'C': 2}.get(abc_class, 2)
    urgency_score = max(0, min(100, score))

    target_position = reorder_point_units + max(1, eoq_units)
    proposed_qty = max(1, eoq_units, target_position - current_on_hand)
    estimated_order_value = (Decimal(proposed_qty) * unit_cost).quantize(
        Decimal('0.01'),
        rounding=ROUND_HALF_UP,
    )

    return {
        'needs_replenishment': current_on_hand <= reorder_point_units,
        'urgency': urgency,
        'urgency_score': urgency_score,
        'days_of_cover': days_of_cover,
        'proposed_qty': proposed_qty,
        'estimated_order_value': estimated_order_value,
    }
