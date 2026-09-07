import pytest
from backend.services.substation_grid_telemetry_service import (
    SubstationGridTelemetryService,
    FeederVoltageStatus,
    ApplianceProtectionAction
)


@pytest.fixture
def grid_service():
    return SubstationGridTelemetryService()


def test_voltage_status_evaluation(grid_service):
    # Test optimal
    assert grid_service.evaluate_voltage_status(230.0) == FeederVoltageStatus.OPTIMAL
    assert grid_service.evaluate_voltage_status(220.0) == FeederVoltageStatus.OPTIMAL
    
    # Test sag
    assert grid_service.evaluate_voltage_status(205.0) == FeederVoltageStatus.MILD_SAG
    assert grid_service.evaluate_voltage_status(180.0) == FeederVoltageStatus.SEVERE_SAG
    assert grid_service.evaluate_voltage_status(150.0) == FeederVoltageStatus.BROWNOUT

    # Test surge
    assert grid_service.evaluate_voltage_status(255.0) == FeederVoltageStatus.MILD_SWELL
    assert grid_service.evaluate_voltage_status(280.0) == FeederVoltageStatus.SEVERE_SURGE

    # Test outage
    assert grid_service.evaluate_voltage_status(0.0) == FeederVoltageStatus.TOTAL_OUTAGE
    assert grid_service.evaluate_voltage_status(230.0, is_breaker_closed=False) == FeederVoltageStatus.TOTAL_OUTAGE


def test_appliance_protective_actions(grid_service):
    action_normal = grid_service.determine_appliance_action(FeederVoltageStatus.OPTIMAL, "air_conditioner")
    assert action_normal == ApplianceProtectionAction.NORMAL_OPERATION

    action_surge = grid_service.determine_appliance_action(FeederVoltageStatus.SEVERE_SURGE, "refrigerator")
    assert action_surge == ApplianceProtectionAction.ISOLATE_MAINS_IMMEDIATE

    action_sag_ac = grid_service.determine_appliance_action(FeederVoltageStatus.SEVERE_SAG, "air_conditioner")
    assert action_sag_ac == ApplianceProtectionAction.ENABLE_COMPRESSOR_DELAY

    action_outage = grid_service.determine_appliance_action(FeederVoltageStatus.TOTAL_OUTAGE, "washing_machine")
    assert action_outage == ApplianceProtectionAction.POSTPONE_SERVICE_VISIT


def test_telemetry_packet_ingest_and_alert_generation(grid_service):
    res = grid_service.ingest_telemetry_packet(
        feeder_id="FDR-GUN-01-MARYMATHA",
        voltage_r=140.0,
        voltage_y=142.0,
        voltage_b=138.0,
        current_amperes=120.0
    )
    assert res["status"] == FeederVoltageStatus.BROWNOUT.value
    assert res["incident_flag"] is True

    status = grid_service.get_feeder_status("FDR-GUN-01-MARYMATHA")
    assert status["has_active_incident"] is True
    assert "FDR-GUN-01-MARYMATHA" in status["incident"]["advisory"]


def test_ward_grid_health(grid_service):
    health = grid_service.get_ward_grid_health(14)
    assert "ward_id" in health
    assert health["ward_id"] == 14
    assert isinstance(health["grid_health_score_pct"], float)
    assert len(health["associated_feeders"]) > 0


def test_substations_directory_listing(grid_service):
    substations = grid_service.list_all_substations()
    assert len(substations) >= 5
    ids = [s["substation_id"] for s in substations]
    assert "SS-VJA-GUNADALA" in ids
    assert "SS-VJA-BENZCIRCLE" in ids
