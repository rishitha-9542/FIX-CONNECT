"""
FixConnect - Regulatory Compliance & Environmental Audit Test Suite
Tests refrigerant gas recovery logging (R32 / R410A), CO2 emissions abated calculation,
e-waste disposal verification, and environmental impact reporting.
"""

import pytest
from backend.services.regulatory_compliance_audit_service import (
    RegulatoryComplianceAuditService,
    regulatory_compliance_service
)


class TestRegulatoryComplianceAuditService:

    @pytest.fixture
    def service(self):
        return RegulatoryComplianceAuditService()

    def test_log_refrigerant_recovery_compliant(self, service):
        # 600g of R32 recovered (GWP = 675)
        # CO2 abated = (600 / 1000) * 675 = 405.0 kg CO2
        res = service.log_refrigerant_recovery(
            booking_id=12001,
            technician_id=101,
            refrigerant_type="R32",
            recovered_grams=600.0,
            recovery_cylinder_serial="CYL-R32-AP-8841",
            was_vented_to_atmosphere=False
        )
        assert res["is_compliant"] is True
        assert res["refrigerant"] == "R32"
        assert res["co2_emissions_abated_kg"] == 405.0

    def test_log_refrigerant_recovery_illegal_venting(self, service):
        res = service.log_refrigerant_recovery(
            booking_id=12002,
            technician_id=102,
            refrigerant_type="R410A",
            recovered_grams=800.0,
            recovery_cylinder_serial="NONE",
            was_vented_to_atmosphere=True
        )
        assert res["is_compliant"] is False
        assert res["co2_emissions_abated_kg"] == 0.0

    def test_log_ewaste_component_disposal(self, service):
        res = service.log_ewaste_component_disposal(
            component_type="Scrap Inverter PCB",
            oem_brand="LG",
            weight_kg=1.85,
            certified_recycler_id="APPCB-RECYCLER-VJA-01"
        )
        assert res["certificate_status"] == "CERTIFIED_RECYCLED"
        assert res["weight_kg"] == 1.85

    def test_environmental_impact_summary(self, service):
        service.log_refrigerant_recovery(12003, 101, "R32", 1000.0, "CYL-01")
        service.log_ewaste_component_disposal("Scrap Copper Tubing", "Generic", 5.5)

        summary = service.get_environmental_impact_summary()
        assert summary["total_recovery_events"] == 1
        assert summary["refrigerant_reclaimed_kg"] == 1.0
        assert summary["total_ewaste_diverted_from_landfill_kg"] == 5.5
        assert summary["appcb_compliance_rating"] == "GRADE_A_EXCELLENT"
