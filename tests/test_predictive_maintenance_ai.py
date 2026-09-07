import pytest
from backend.services.predictive_maintenance_ai_service import (
    PredictiveMaintenanceAIService,
    ComponentDegradationStage,
    VibrationSeverityBand
)


@pytest.fixture
def ai_service():
    return PredictiveMaintenanceAIService()


def test_weibull_failure_probability_progression(ai_service):
    # At low hours (e.g. 500 hrs), failure prob should be very low (< 5%)
    f_low, rel_low, haz_low = ai_service.calculate_weibull_failure_probability("ac_inverter_compressor", 500.0)
    assert f_low < 0.05
    assert rel_low > 0.95

    # At near characteristic life eta (32000 hrs), cumulative failure prob should be ~63.2%
    f_eta, rel_eta, haz_eta = ai_service.calculate_weibull_failure_probability("ac_inverter_compressor", 32000.0)
    assert abs(f_eta - 0.632) < 0.05


def test_remaining_useful_life_estimation(ai_service):
    rul = ai_service.estimate_remaining_useful_life("washing_machine_drum_bearing", 2000.0)
    assert rul > 5000.0

    # For appliance nearing failure, RUL should decrease
    rul_late = ai_service.estimate_remaining_useful_life("washing_machine_drum_bearing", 12000.0)
    assert rul_late < rul


def test_vibration_severity_evaluation(ai_service):
    assert ai_service.evaluate_vibration_severity(0.50) == VibrationSeverityBand.CLASS_A_EXCELLENT
    assert ai_service.evaluate_vibration_severity(1.20) == VibrationSeverityBand.CLASS_B_ACCEPTABLE
    assert ai_service.evaluate_vibration_severity(3.10) == VibrationSeverityBand.CLASS_C_UNSATISFACTORY
    assert ai_service.evaluate_vibration_severity(5.80) == VibrationSeverityBand.CLASS_D_UNACCEPTABLE


def test_component_health_critical_replacement(ai_service):
    # High hours + severe vibration -> CRITICAL_FAILURE_IMMINENT
    report = ai_service.analyze_component_health(
        appliance_id="APP-WM-99",
        component_name="washing_machine_drum_bearing",
        operating_hours=15000.0,
        vibration_rms_mms=5.20
    )
    assert report.degradation_stage == ComponentDegradationStage.CRITICAL_FAILURE_IMMINENT
    assert report.is_immediate_replacement_required is True
    assert "Immediate replacement" in report.recommended_maintenance_action


def test_fleet_reliability_summary(ai_service):
    fleet = [
        {"id": "APP-1", "component": "ac_inverter_compressor", "hours": 2000, "vibration_rms": 0.6},
        {"id": "APP-2", "component": "washing_machine_drum_bearing", "hours": 16000, "vibration_rms": 4.8},
        {"id": "APP-3", "component": "refrigerator_compressor", "hours": 6000, "vibration_rms": 0.9}
    ]
    summary = ai_service.generate_fleet_reliability_summary(fleet)
    assert summary["total_appliances_audited"] == 3
    assert summary["critical_replacement_count"] >= 1
    assert "fleet_health_index_pct" in summary
