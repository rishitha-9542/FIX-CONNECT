"""
FixConnect - Appliance Energy Audit & ISEER Calculator Test Suite
Tests ISEER calculation, BEE star rating classification, and power waste
calculations based on APCPDCL electricity tariff slabs in Andhra Pradesh.
"""

import pytest
from backend.services.appliance_energy_audit_service import (
    ApplianceEnergyAuditService,
    appliance_energy_audit_service
)


class TestApplianceEnergyAuditService:

    @pytest.fixture
    def service(self):
        return ApplianceEnergyAuditService()

    def test_calculate_iseer_5_star(self, service):
        # 5000W cooling capacity with 1500 kWh annual consumption
        # CSTL = 5000 * 1600 = 8,000,000 Wh
        # CSEC = 1500 * 1000 = 1,500,000 Wh
        # ISEER = 8,000,000 / 1,500,000 = 5.33 -> 5-Star
        res = service.calculate_iseer(cooling_capacity_watts=5000.0, annual_power_consumption_kwh=1500.0)
        assert res["iseer"] == 5.33
        assert res["bee_star_rating"] == 5

    def test_calculate_iseer_3_star(self, service):
        # 5000W cooling with 2050 kWh annual consumption
        # ISEER = 8,000,000 / 2,050,000 ≈ 3.90 -> 3-Star
        res = service.calculate_iseer(cooling_capacity_watts=5000.0, annual_power_consumption_kwh=2050.0)
        assert res["iseer"] == 3.90
        assert res["bee_star_rating"] == 3

    def test_compute_power_waste_and_apcpdcl_savings(self, service):
        # 1.5 kW AC running 8h/day (240 hours/month -> nominal 360 kWh)
        # Moderate dirt (+20%) + 10% gas loss (+5%) = +25% power draw
        res = service.compute_power_waste_from_dirt_and_gas_loss(
            nominal_kw=1.5,
            daily_running_hours=8.0,
            coil_dirt_severity="MODERATE",
            refrigerant_shortage_pct=10.0
        )
        assert res["nominal_monthly_kwh"] == 360.0
        assert res["actual_monthly_kwh"] > 360.0
        assert res["wasted_monthly_kwh"] > 0
        assert res["projected_monthly_savings_inr"] > 0
        assert res["payback_months_for_deep_clean"] <= 2.5
