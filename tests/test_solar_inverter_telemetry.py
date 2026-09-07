import pytest
from backend.services.solar_inverter_telemetry_service import (
    SolarInverterTelemetryService,
    GridExportStatus
)


@pytest.fixture
def solar_service():
    return SolarInverterTelemetryService()


def test_pv_power_calculation(solar_service):
    p = solar_service.calculate_pv_input_power(380.0, 8.0, 375.0, 8.0)
    assert p == (380.0 * 8.0) + (375.0 * 8.0)
    assert p > 5000.0


def test_grid_interaction_modes(solar_service):
    # Surplus generation -> Exporting
    mode, delta = solar_service.determine_grid_interaction_mode(pv_generation_watts=4000.0, home_load_watts=1500.0)
    assert mode == GridExportStatus.EXPORTING_TO_GRID
    assert delta == 2500.0

    # Deficit generation -> Importing
    mode_imp, delta_imp = solar_service.determine_grid_interaction_mode(pv_generation_watts=1000.0, home_load_watts=2500.0)
    assert mode_imp == GridExportStatus.IMPORTING_FROM_GRID
    assert delta_imp == 1500.0

    # Grid down -> Islanded
    mode_isl, _ = solar_service.determine_grid_interaction_mode(pv_generation_watts=3000.0, home_load_watts=2000.0, grid_available=False)
    assert mode_isl == GridExportStatus.ISLANDED_GRID_DOWN


def test_net_metering_surplus_settlement(solar_service):
    # Imported 200 units, Exported 350 units -> Net -150 units surplus
    settlement = solar_service.compute_net_metering_bill("AP-VJA-1234", "OCT-2025", 200.0, 350.0)
    assert settlement.net_billed_units == -150.0
    assert settlement.aperc_feedin_credit_rs == 150.0 * 2.25
    assert settlement.final_payable_amount_rs == 50.0 # Fixed minimum charges
    assert "credit" in settlement.advisory_english.lower() or "surplus" in settlement.advisory_english.lower()


def test_net_metering_deficit_settlement(solar_service):
    # Imported 400 units, Exported 150 units -> Net 250 units imported
    settlement = solar_service.compute_net_metering_bill("AP-VJA-1234", "NOV-2025", 400.0, 150.0)
    assert settlement.net_billed_units == 250.0
    assert settlement.aperc_feedin_credit_rs == 0.0
    assert settlement.final_payable_amount_rs > 500.0


def test_inverter_status_snapshot(solar_service):
    status = solar_service.get_inverter_status("INV-VJA-SOLAR-01")
    assert status is not None
    assert status["inverter_id"] == "INV-VJA-SOLAR-01"
    assert status["dc_pv_power_watts"] > 0
    assert "grid_status" in status
