"""
FIXCONNECT - Vendor Portal Sync Validators
"""


class VendorSyncError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_catalog_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise VendorSyncError("JSON body required", 400)
    sku = str(payload.get('sku_code', '')).upper().strip()
    vendor = str(payload.get('vendor_name', '')).strip()
    part = str(payload.get('part_name', '')).strip()
    category = str(payload.get('device_category', 'GENERAL')).upper().strip()
    if len(sku) < 3 or not vendor or not part:
        raise VendorSyncError("sku_code, vendor_name, and part_name are required", 400)
    try:
        unit_cost = float(payload.get('unit_cost_inr', 0.0))
        qty = int(payload.get('available_qty', 0))
        lead = int(payload.get('lead_time_days', 2))
    except (TypeError, ValueError) as exc:
        raise VendorSyncError("unit_cost_inr, available_qty, and lead_time_days must be numeric", 400) from exc
    if unit_cost <= 0 or qty < 0 or lead < 0:
        raise VendorSyncError("Invalid positive cost / non-negative inventory bounds", 422)
    return {
        'sku_code': sku,
        'vendor_name': vendor,
        'part_name': part,
        'device_category': category,
        'unit_cost_inr': round(unit_cost, 2),
        'available_qty': qty,
        'lead_time_days': lead,
        'is_active': bool(payload.get('is_active', True)),
    }


def validate_three_way_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise VendorSyncError("JSON body required", 400)
    po_number = str(payload.get('po_number', '')).upper().strip()
    if len(po_number) < 3:
        raise VendorSyncError("po_number is required", 400)
    try:
        po_amt = float(payload.get('po_amount_inr', 0.0))
        grn_amt = float(payload.get('grn_amount_inr', 0.0))
        inv_amt = float(payload.get('invoice_amount_inr', 0.0))
    except (TypeError, ValueError) as exc:
        raise VendorSyncError("Amounts must be numeric", 400) from exc
    if po_amt <= 0 or grn_amt < 0 or inv_amt < 0:
        raise VendorSyncError("PO amount must be positive and GRN/Invoice non-negative", 422)
    return {
        'po_number': po_number,
        'po_amount_inr': round(po_amt, 2),
        'grn_amount_inr': round(grn_amt, 2),
        'invoice_amount_inr': round(inv_amt, 2),
    }
