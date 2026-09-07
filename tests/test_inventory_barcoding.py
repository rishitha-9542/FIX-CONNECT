"""
FixConnect - Inventory Barcoding & Serialization Test Suite
Tests Code 128 Mod 103 checksum calculation, GS1-128 serial generation,
and scanner verification against expected SKU.
"""

import pytest
from backend.services.inventory_barcoding_service import (
    InventoryBarcodingService,
    inventory_barcoding_service
)


class TestInventoryBarcodingService:

    @pytest.fixture
    def service(self):
        return InventoryBarcodingService()

    def test_compute_code128_checksum(self, service):
        # Empty string
        assert service.compute_code128_checksum("") == 0
        # Valid checksum range is 0 to 102
        cs = service.compute_code128_checksum("0890CAP45500000-B2026-SN001")
        assert 0 <= cs <= 102

    def test_generate_serialized_barcode(self, service):
        res = service.generate_serialized_barcode(
            sku="SKU-CAP-45-5",
            batch_number="B202609A",
            serial_sequence=142,
            manufacturing_year=2026
        )
        assert res["sku"] == "SKU-CAP-45-5"
        assert res["country_of_origin"] == "India (890)"
        assert res["barcode_format"] == "CODE_128_B"
        assert "SN2026000142" in res["serial_number"]
        assert "0890SKUCAP455" in res["gtin_14"]

    def test_verify_scanned_barcode_valid(self, service):
        raw = "0890SKUCAP45500-B202609A-SN2026000142"
        res = service.verify_scanned_barcode(raw, expected_sku="SKU-CAP-45-5")
        assert res["valid"] is True
        assert res["batch_number"] == "B202609A"
        assert res["status"] == "VERIFIED_AUTHENTIC_OEM"

    def test_verify_scanned_barcode_malformed(self, service):
        res = service.verify_scanned_barcode("MALFORMEDSTRING", expected_sku="SKU-CAP")
        assert res["valid"] is False
        assert "Malformed" in res["error"]
