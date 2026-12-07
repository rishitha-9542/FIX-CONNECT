"""
FIXCONNECT - Warehouse Transfers Validators
"""


class WarehouseTransferError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_transfer_request(payload: dict) -> dict:
    src = str(payload.get('source_hub_code', '')).upper().strip()
    dst = str(payload.get('dest_hub_code', '')).upper().strip()
    sku = str(payload.get('sku_code', '')).upper().strip()
    qty = int(payload.get('qty_requested', 0))
    if not src or not dst or src == dst or not sku or qty <= 0:
        raise WarehouseTransferError("Distinct source_hub_code & dest_hub_code, sku_code, and positive qty required", 400)
    return {'source_hub_code': src[:24], 'dest_hub_code': dst[:24], 'sku_code': sku[:40], 'qty_requested': qty}
