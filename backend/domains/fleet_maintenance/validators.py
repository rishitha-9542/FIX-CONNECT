"""
FIXCONNECT - Fleet Maintenance Validators
"""

VALID_VEHICLE_TYPES = {'EV_SCOOTER', 'MOTORBIKE', 'SERVICE_VAN'}
VALID_SERVICE_TYPES = {'PERIODIC', 'BATTERY_SWAP', 'BRAKE_OVERHAUL', 'TYRE'}


class FleetError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_vehicle_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise FleetError("JSON body required", 400)
    reg = str(payload.get('vehicle_reg', '')).upper().strip()
    vtype = str(payload.get('vehicle_type', 'EV_SCOOTER')).upper().strip()
    ins_exp = str(payload.get('insurance_expiry', '')).strip()
    puc_exp = str(payload.get('puc_expiry', ins_exp)).strip()
    if len(reg) < 5 or len(ins_exp) != 10:
        raise FleetError("Valid vehicle_reg and YYYY-MM-DD insurance_expiry required", 400)
    if vtype not in VALID_VEHICLE_TYPES:
        raise FleetError(f"Unsupported vehicle_type '{vtype}'", 400)
    try:
        tech_id = int(payload.get('technician_id', 0))
        odo = int(payload.get('odometer_km', 0))
    except (TypeError, ValueError) as exc:
        raise FleetError("technician_id and odometer_km must be integers", 400) from exc
    if tech_id <= 0 or odo < 0:
        raise FleetError("Invalid technician_id or negative odometer", 422)
    return {
        'vehicle_reg': reg[:24],
        'technician_id': tech_id,
        'vehicle_type': vtype,
        'odometer_km': odo,
        'insurance_expiry': ins_exp[:10],
        'puc_expiry': puc_exp[:10],
    }
