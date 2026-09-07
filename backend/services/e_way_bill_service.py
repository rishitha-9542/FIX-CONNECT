"""
FixConnect - E-Way Bill & Inter-District Consignment Generation Service
Generates National Informatics Centre (NIC) compliant E-Way Bill JSON manifests
for spare parts consignments exceeding Rs. 50,000 threshold within Andhra Pradesh.
Calculates statutory validity periods (1 day per 200 km) and transporter details.
"""

import math
from datetime import datetime, date, timedelta
from typing import Dict, List, Any, Optional, Tuple


class EWayBillService:
    """
    Statutory Electronic Way Bill Engine under Andhra Pradesh GST Rules.
    Generates Part-A (Consignor/Consignee tax details) and Part-B (Vehicle transport details).
    """

    MANDATORY_EWAY_THRESHOLD_INR = 50000.0  # Rs. 50,000 statutory limit
    AP_STATE_CODE = "37"

    # Authorized FixConnect Transport Vehicles
    REGISTERED_TRANSPORTERS = {
        "TRANS_VJA_01": {"name": "FixConnect Logistics Express", "gstin": "37AAFCE1209A1ZB", "transporter_id": "37AAFCE1209"},
        "TRANS_AP_02": {"name": "Navata Road Transport Vijayawada", "gstin": "37AAACN0192A1Z1", "transporter_id": "37AAACN0192"}
    }

    def __init__(self):
        self.generated_eway_bills: Dict[str, Dict[str, Any]] = {}

    def calculate_validity_period_days(self, distance_km: float, is_over_dimensional_cargo: bool = False) -> int:
        """
        Calculates statutory E-Way Bill validity:
        - Regular cargo: 1 day for every 200 km (or part thereof)
        - Over dimensional cargo: 1 day for every 20 km
        """
        if distance_km <= 0:
            return 1
        
        km_per_day = 20.0 if is_over_dimensional_cargo else 200.0
        days = int(math.ceil(distance_km / km_per_day))
        return max(1, days)

    def generate_eway_bill(
        self,
        eway_bill_no: str,
        consignor_gstin: str,
        consignor_name: str,
        consignor_pincode: str,
        consignee_gstin: str,
        consignee_name: str,
        consignee_pincode: str,
        invoice_no: str,
        invoice_date_str: str,
        item_list: List[Dict[str, Any]],
        vehicle_number: str,
        transporter_id: str,
        approximate_distance_km: float = 35.0
    ) -> Dict[str, Any]:
        """
        Creates formal E-Way Bill payload adhering to NIC ewaybill.nic.in schema.
        """
        # Calculate totals
        taxable_val = 0.0
        cgst_val = 0.0
        sgst_val = 0.0
        processed_items = []

        for it in item_list:
            qty = it.get("quantity", 1)
            rate = it.get("unit_price", 0.0)
            line_val = qty * rate
            hsn = it.get("hsn_code", "841430")
            cgst_line = round(line_val * 0.09, 2)
            sgst_line = round(line_val * 0.09, 2)

            taxable_val += line_val
            cgst_val += cgst_line
            sgst_val += sgst_line

            processed_items.append({
                "product_name": it.get("name"),
                "hsn_code": hsn,
                "quantity": qty,
                "taxable_value": round(line_val, 2),
                "cgst_amount": cgst_line,
                "sgst_amount": sgst_line,
                "total_item_value": round(line_val + cgst_line + sgst_line, 2)
            })

        total_tax = round(cgst_val + sgst_val, 2)
        total_invoice_value = round(taxable_val + total_tax, 2)

        is_mandatory = total_invoice_value >= self.MANDATORY_EWAY_THRESHOLD_INR
        validity_days = self.calculate_validity_period_days(approximate_distance_km)

        gen_date = datetime.now()
        valid_until = gen_date + timedelta(days=validity_days)

        payload = {
            "eway_bill_no": eway_bill_no,
            "is_mandatory": is_mandatory,
            "status": "ACTIVE_GENERATED",
            "generation_timestamp": gen_date.isoformat(),
            "valid_until_timestamp": valid_until.isoformat(),
            "validity_days": validity_days,
            "distance_km": approximate_distance_km,
            "part_a": {
                "supply_type": "OUTWARD",
                "sub_supply_type": "SUPPLY",
                "doc_type": "TAX_INVOICE",
                "doc_no": invoice_no,
                "doc_date": invoice_date_str,
                "from_gstin": consignor_gstin,
                "from_trd_name": consignor_name,
                "from_pincode": consignor_pincode,
                "to_gstin": consignee_gstin,
                "to_trd_name": consignee_name,
                "to_pincode": consignee_pincode,
                "total_taxable_amount": round(taxable_val, 2),
                "cgst_amount": round(cgst_val, 2),
                "sgst_amount": round(sgst_val, 2),
                "igst_amount": 0.0,
                "total_invoice_amount": total_invoice_value,
                "items": processed_items
            },
            "part_b": {
                "transport_mode": "ROAD",
                "vehicle_number": vehicle_number.strip().upper(),
                "transporter_id": transporter_id,
                "transporter_name": self.REGISTERED_TRANSPORTERS.get(transporter_id, {}).get("name", "FixConnect Fleet")
            }
        }

        self.generated_eway_bills[eway_bill_no] = payload
        return payload

    def verify_eway_bill_active(self, eway_bill_no: str) -> Dict[str, Any]:
        """Validates if an E-Way Bill is currently active and within statutory validity dates."""
        bill = self.generated_eway_bills.get(eway_bill_no)
        if not bill:
            return {"valid": False, "error": f"E-Way Bill {eway_bill_no} not found"}

        now = datetime.now()
        valid_until = datetime.fromisoformat(bill["valid_until_timestamp"])
        is_expired = now > valid_until

        return {
            "valid": not is_expired,
            "eway_bill_no": eway_bill_no,
            "status": "EXPIRED" if is_expired else "ACTIVE",
            "valid_until": bill["valid_until_timestamp"],
            "invoice_amount": bill["part_a"]["total_invoice_amount"]
        }


# Global singleton instance
eway_bill_service = EWayBillService()
