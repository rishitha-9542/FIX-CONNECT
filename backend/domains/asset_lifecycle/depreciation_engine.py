"""
FIXCONNECT - Appliance Depreciation, IoT Error-Code Decoder & BER Advisory Engine
Zero external API dependencies. Deterministic engineering heuristics for Vijayawada metro
voltage conditions (230V +/- 10%, coastal/riverine thermal wear).
"""

from datetime import date, datetime


ERROR_CODE_KNOWLEDGE = {
    'AIR_CONDITIONER': {
        'E1': ('INDOOR_COIL_SENSOR', 'MEDIUM', 'Indoor thermistor open/short circuit detected', 1450.0, False),
        'E4': ('COMPRESSOR_DISCHARGE', 'CRITICAL', 'High discharge temperature or refrigerant undercharge', 4200.0, True),
        'EC': ('REFRIGERANT_LOOP', 'HIGH', 'Coolant pressure drop across evaporator manifold', 3600.0, True),
        'P4': ('INVERTER_IPM_BOARD', 'CRITICAL', 'Inverter drive module over-current trip', 6800.0, True),
        'F1': ('AMBIENT_TEMP_PROBE', 'LOW', 'Ambient air probe calibration drift', 850.0, False),
    },
    'WASHING_MACHINE': {
        '4C': ('WATER_INLET_VALVE', 'MEDIUM', 'Water inlet flow timeout or dual solenoid coil fault', 1450.0, False),
        '5E': ('DRAIN_PUMP_IMPELLER', 'MEDIUM', 'Drain pump obstruction or motor thermal lockout', 1650.0, False),
        'UE': ('DRUM_SUSPENSION', 'LOW', 'Unbalanced drum load or damper rod fatigue', 1900.0, False),
        '3E': ('TACHO_MOTOR_DRIVE', 'CRITICAL', 'Direct-drive stator hall sensor anomaly', 4800.0, True),
        'LE': ('PCB_MOTOR_LOCK', 'HIGH', 'Main relay board current surge protection trip', 3900.0, True),
    },
    'REFRIGERATOR': {
        'DF': ('DEFROST_HEATER', 'HIGH', 'Evaporator defrost heater thermal fuse open', 2100.0, True),
        'FF': ('EVAPORATOR_FAN', 'MEDIUM', 'Freezer circulation fan bearing seized', 1750.0, False),
        'SY_EF': ('DAMPER_THERMOSTAT', 'MEDIUM', 'Fresh food air damper actuator stuck', 2200.0, False),
        'CL': ('SEALED_COMPRESSOR', 'CRITICAL', 'Inverter compressor locked rotor / low R600a charge', 7400.0, True),
    },
    'TELEVISION': {
        'BL2': ('LED_BACKLIGHT_STRIP', 'HIGH', 'LED array open circuit with sound-only output', 3400.0, True),
        'TC1': ('TCON_DISPLAY_LOGIC', 'HIGH', 'T-Con timing board LVDS sync loss', 2900.0, False),
        'PW4': ('SMPS_POWER_RAIL', 'CRITICAL', 'Power board standby 12V rail ripple failure', 3800.0, True),
    },
}

DEFAULT_INTERVAL_DAYS = {
    'AIR_CONDITIONER': 120,
    'WASHING_MACHINE': 180,
    'REFRIGERATOR': 240,
    'WATER_PURIFIER': 90,
    'TELEVISION': 365,
    'MICROWAVE': 240,
    'GEYSER': 180,
    'LAPTOP_PC': 180,
}


def decode_error_code(category: str, error_code: str, voltage_v: float | None = None, ambient_temp_c: float | None = None) -> dict:
    """Maps raw appliance fault code + electrical/thermal readings into structured diagnostic metadata."""
    cat_catalog = ERROR_CODE_KNOWLEDGE.get(category, {})
    matched = cat_catalog.get(error_code.upper())

    if matched:
        subsystem, severity, summary, est_cost, auto_pm = matched
    else:
        subsystem = 'GENERAL_CONTROL_BOARD'
        severity = 'MEDIUM'
        summary = f"Unindexed fault '{error_code}' on {category}; doorstep multimeter check advised."
        est_cost = 1800.0
        auto_pm = False

    risk_notes = []
    if voltage_v is not None and (voltage_v < 195.0 or voltage_v > 252.0):
        severity = 'HIGH' if severity in {'LOW', 'MEDIUM'} else 'CRITICAL'
        auto_pm = True
        est_cost = round(est_cost + 650.0, 2)
        risk_notes.append(f"Grid voltage excursion ({voltage_v}V) increases SMPS/coil burn risk")

    if ambient_temp_c is not None and ambient_temp_c >= 42.0 and category in {'AIR_CONDITIONER', 'REFRIGERATOR'}:
        if severity == 'LOW':
            severity = 'MEDIUM'
        auto_pm = True
        risk_notes.append(f"High thermal load ({ambient_temp_c}C) reduces condenser heat rejection margin")

    full_summary = f"{summary}. {' '.join(risk_notes)}".strip()
    return {
        'component_subsystem': subsystem,
        'severity': severity,
        'diagnostic_summary': full_summary,
        'estimated_repair_cost_inr': round(est_cost, 2),
        'auto_pm_triggered': bool(auto_pm),
    }


def compute_declining_book_value(
    purchase_price_inr: float,
    purchase_date_iso: str,
    expected_lifespan_years: int,
    as_of: date | None = None,
) -> dict:
    """Computes straight-line floor vs double-declining book value and annual efficiency penalty."""
    ref_date = as_of or date.today()
    p_date = datetime.strptime(purchase_date_iso, '%Y-%m-%d').date()
    age_days = max(0, (ref_date - p_date).days)
    age_years = round(age_days / 365.25, 2)

    salvage_floor = round(purchase_price_inr * 0.12, 2)
    depreciable_base = max(0.0, purchase_price_inr - salvage_floor)

    ratio_elapsed = min(1.0, age_years / max(1, expected_lifespan_years))
    straight_line_val = round(max(salvage_floor, purchase_price_inr - depreciable_base * ratio_elapsed), 2)

    # Double-declining balance using annual rate clamped smoothly
    annual_ddb_rate = min(0.45, 1.65 / max(2, expected_lifespan_years))
    ddb_val = round(max(salvage_floor, purchase_price_inr * ((1.0 - annual_ddb_rate) ** age_years)), 2)

    return {
        'age_years': age_years,
        'remaining_useful_years': round(max(0.0, expected_lifespan_years - age_years), 2),
        'salvage_floor_inr': salvage_floor,
        'straight_line_value_inr': straight_line_val,
        'declining_book_value_inr': ddb_val,
    }


def evaluate_repair_vs_replace(
    purchase_price_inr: float,
    purchase_date_iso: str,
    expected_lifespan_years: int,
    annual_kwh_baseline: float,
    proposed_repair_cost_inr: float,
    replacement_price_inr: float,
    cumulative_repair_spend_inr: float = 0.0,
    tariff_inr_per_kwh: float = 7.25,
) -> dict:
    """
    Computes Beyond Economical Repair (BER) ratio, energy savings payback,
    and clear REPAIR / MONITOR_AND_PLAN / REPLACE_RECOMMENDED decision.
    """
    dep = compute_declining_book_value(purchase_price_inr, purchase_date_iso, expected_lifespan_years)
    book_val = dep['declining_book_value_inr']
    age_years = dep['age_years']

    # Older appliances lose ~3.2% thermal/motor efficiency annually; new inverter unit saves ~22% energy
    efficiency_drag = min(0.32, age_years * 0.032)
    extra_kwh = annual_kwh_baseline * (efficiency_drag + 0.14)
    annual_energy_savings_inr = round(extra_kwh * tariff_inr_per_kwh, 2)

    ber_ratio = round(proposed_repair_cost_inr / max(1.0, book_val), 4)
    lifetime_burden_ratio = round((cumulative_repair_spend_inr + proposed_repair_cost_inr) / max(1.0, replacement_price_inr), 4)

    net_upgrade_gap = max(1.0, replacement_price_inr - proposed_repair_cost_inr)
    monthly_savings = max(25.0, annual_energy_savings_inr / 12.0)
    payback_months = round(net_upgrade_gap / monthly_savings, 1)

    if ber_ratio >= 0.65 or lifetime_burden_ratio >= 0.72 or (dep['remaining_useful_years'] <= 1.2 and ber_ratio >= 0.40):
        recommendation = 'REPLACE_RECOMMENDED'
        rationale = (
            f"Repair quote (INR {proposed_repair_cost_inr:.0f}) reaches {ber_ratio * 100:.1f}% of depreciated "
            f"book value (INR {book_val:.0f}). Replacing yields ~INR {annual_energy_savings_inr:.0f}/yr energy savings."
        )
    elif ber_ratio >= 0.42 or dep['remaining_useful_years'] <= 2.5:
        recommendation = 'MONITOR_AND_PLAN'
        rationale = (
            f"Borderline BER ratio ({ber_ratio:.2f}) with {dep['remaining_useful_years']:.1f} yrs useful life left. "
            f"Repair is viable now, but budget replacement within 12-18 months."
        )
    else:
        recommendation = 'REPAIR_RECOMMENDED'
        rationale = (
            f"Economical repair at {ber_ratio * 100:.1f}% of remaining book value (INR {book_val:.0f}) with "
            f"{dep['remaining_useful_years']:.1f} yrs expected service life remaining."
        )

    return {
        'age_years': age_years,
        'depreciated_book_value_inr': book_val,
        'annual_energy_savings_inr': annual_energy_savings_inr,
        'ber_ratio': ber_ratio,
        'lifetime_burden_ratio': lifetime_burden_ratio,
        'payback_months': payback_months,
        'recommendation': recommendation,
        'rationale': rationale,
    }


def compute_updated_health_score(current_score: int, severity: str, pending_pm_count: int = 0) -> int:
    penalty_map = {'LOW': 4, 'MEDIUM': 9, 'HIGH': 16, 'CRITICAL': 26}
    drop = penalty_map.get(severity.upper(), 8) + min(10, pending_pm_count * 2)
    return max(15, min(100, int(current_score) - drop))
