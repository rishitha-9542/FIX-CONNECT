"""
FIXCONNECT - GST & TDS Challans Validators
"""

VALID_TDS_SECTIONS = {'194C', '194J', '194H'}


class TdsChallanError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def validate_batch_payload(fiscal_period, section_code, technician_id, gross_payout_inr, tds_rate_pct):
    period = (fiscal_period or '').strip()
    section = (section_code or '').strip().upper()
    if not period:
        raise TdsChallanError('Fiscal period is required')
    if section not in VALID_TDS_SECTIONS:
        raise TdsChallanError(f'Unsupported TDS section: {section}')
    if not technician_id or technician_id < 1:
        raise TdsChallanError('Valid technician_id is required')
    if gross_payout_inr <= 0 or tds_rate_pct <= 0 or tds_rate_pct > 30:
        raise TdsChallanError('Invalid gross payout or TDS percentage')
    tds_amount = round(gross_payout_inr * (tds_rate_pct / 100.0), 2)
    return period, section, tds_amount


def validate_deposit_codes(bsr_code, challan_cin):
    bsr = (bsr_code or '').strip()
    cin = (challan_cin or '').strip().upper()
    if len(bsr) < 6 or len(cin) < 6:
        raise TdsChallanError('BSR code and Challan CIN must each be at least 6 characters')
    return bsr, cin
