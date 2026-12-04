"""
FIXCONNECT - Quality Operations Engineering Evaluator, Risk Sampler & Scorecards
Extends QualityAssuranceService defaults without duplicating checklists.
"""

import csv
import hashlib
import io
from typing import Iterable

from backend.services.quality_assurance_service import QualityAssuranceService


ENGINEERING_TELEMETRY_BOUNDS = {
    'AIR_CONDITIONER': {
        'delta_t_c': {'min': 9.0, 'max': 22.0, 'label': 'Supply/Return Delta-T (C)'},
        'suction_psi': {'min': 60.0, 'max': 150.0, 'label': 'Suction Pressure (PSI)'},
    },
    'REFRIGERATOR': {
        'freezer_temp_c': {'min': -24.0, 'max': -10.0, 'label': 'Freezer Temp (C)'},
    },
    'WASHING_MACHINE': {
        'earth_resistance_ohm': {'min': 0.0, 'max': 0.5, 'label': 'Earth Continuity (Ohm)'},
        'drain_seconds': {'min': 5.0, 'max': 90.0, 'label': 'Drain Discharge Time (s)'},
    },
}


def resolve_checklist_standards(device_category: str, custom_template=None) -> list[dict]:
    if custom_template is not None:
        return custom_template.to_dict()['checklist_items']
    cat = (device_category or 'AIR_CONDITIONER').strip().upper()
    return QualityAssuranceService.QUALITY_CHECKLISTS.get(
        cat,
        QualityAssuranceService.QUALITY_CHECKLISTS['AIR_CONDITIONER'],
    )


def evaluate_audit_run(
    device_category: str,
    checklist_responses: dict,
    telemetry_metrics: dict | None = None,
    custom_template=None,
    min_pass_score_pct: float = 100.0,
) -> dict:
    """
    Evaluates mandatory checklist items AND quantitative field engineering bounds.
    """
    cat = (device_category or 'AIR_CONDITIONER').strip().upper()
    standards = resolve_checklist_standards(cat, custom_template=custom_template)
    responses = checklist_responses if isinstance(checklist_responses, dict) else {}
    telemetry = telemetry_metrics if isinstance(telemetry_metrics, dict) else {}

    passed_count = 0
    failed_items: list[str] = []

    for rule in standards:
        item_id = rule['item_id']
        if bool(responses.get(item_id, False)):
            passed_count += 1
        elif rule.get('mandatory', True):
            failed_items.append(f"[{item_id}] {rule['desc']}")

    bounds = ENGINEERING_TELEMETRY_BOUNDS.get(cat, {})
    for metric_key, spec in bounds.items():
        if metric_key in telemetry and telemetry[metric_key] is not None:
            try:
                val = float(telemetry[metric_key])
            except (TypeError, ValueError):
                failed_items.append(f"[TELEMETRY:{metric_key}] Non-numeric reading")
                continue
            if val < spec['min'] or val > spec['max']:
                failed_items.append(
                    f"[TELEMETRY:{spec['label']}] {val} outside safe range [{spec['min']}..{spec['max']}]"
                )

    total_checks = max(1, len(standards))
    score_pct = round((passed_count / total_checks) * 100.0, 2)
    is_passed = (len(failed_items) == 0) and (score_pct >= float(min_pass_score_pct))
    return {
        'device_category': cat,
        'compliance_score_pct': score_pct,
        'passed': is_passed,
        'failed_items': failed_items,
        'telemetry_checked': list(k for k in bounds if k in telemetry),
    }


def evaluate_sampling_decision(
    booking_id: str,
    job_amount: float = 0.0,
    has_prior_tech_defect: bool = False,
    baseline_sample_pct: int = 20,
) -> dict:
    """Deterministic risk-weighted QA sampling selector."""
    if has_prior_tech_defect:
        return {'selected': True, 'reason': 'TECH_REWORK_MONITORING', 'sample_rate_pct': 100}
    if float(job_amount or 0) >= 5000.0:
        return {'selected': True, 'reason': 'HIGH_TICKET_THRESHOLD', 'sample_rate_pct': 100}

    digest = int(hashlib.sha256(str(booking_id).encode('utf-8')).hexdigest()[:8], 16) % 100
    selected = digest < max(1, min(100, int(baseline_sample_pct)))
    return {
        'selected': selected,
        'reason': 'RANDOM_BASELINE_SAMPLE' if selected else 'EXEMPT_ROUTINE',
        'sample_rate_pct': int(baseline_sample_pct),
    }


def export_qa_runs_csv(runs: Iterable) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator='\n')
    writer.writerow([
        'audit_code', 'booking_id', 'technician_id', 'device_category',
        'sampling_reason', 'compliance_score_pct', 'passed', 'audited_at',
    ])
    for run in runs:
        code = str(run.audit_code or '')
        if code and code[0] in ('=', '+', '-', '@'):
            code = "'" + code
        writer.writerow([
            code,
            run.booking_id,
            run.technician_id,
            run.device_category,
            run.sampling_reason,
            f"{float(run.compliance_score_pct or 0):.2f}",
            'PASS' if run.passed else 'FAIL',
            run.audited_at.isoformat() if run.audited_at else '',
        ])
    return buf.getvalue()
