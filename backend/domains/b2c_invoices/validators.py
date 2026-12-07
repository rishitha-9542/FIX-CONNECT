"""
FIXCONNECT - B2C Invoices Validators & GST Calculator
"""

DOORSTEP_INSPECTION_CAP_INR = 199.0
VALID_LINE_TYPES = {'LABOR', 'SPARE_PART', 'INSPECTION_FEE', 'DISCOUNT'}


class InvoiceDomainError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def compute_invoice_totals(lines: list[dict]) -> dict:
    if not lines:
        raise InvoiceDomainError("At least one invoice line item is required", 400)
    subtotal = 0.0
    total_tax = 0.0
    prepared = []
    for raw in lines:
        ltype = str(raw.get('line_type', 'LABOR')).upper().strip()
        if ltype not in VALID_LINE_TYPES:
            raise InvoiceDomainError(f"Unsupported line_type '{ltype}'", 400)
        qty = max(1, int(raw.get('qty', 1)))
        unit_price = float(raw.get('unit_price_inr', 0.0))
        if ltype == 'INSPECTION_FEE' and unit_price > DOORSTEP_INSPECTION_CAP_INR:
            unit_price = DOORSTEP_INSPECTION_CAP_INR
        tax_pct = float(raw.get('tax_rate_pct', 18.0))
        taxable = round(qty * unit_price, 2)
        if ltype == 'DISCOUNT':
            taxable = -abs(taxable)
            tax_amt = 0.0
        else:
            tax_amt = round(taxable * (tax_pct / 100.0), 2)
        subtotal += taxable
        total_tax += tax_amt
        prepared.append({
            'line_type': ltype,
            'description': str(raw.get('description', ltype))[:140],
            'hsn_sac_code': str(raw.get('hsn_sac_code', '998729'))[:16],
            'qty': qty,
            'unit_price_inr': round(unit_price, 2),
            'tax_rate_pct': round(tax_pct, 2),
            'line_total_inr': round(taxable + tax_amt, 2),
        })

    cgst = round(total_tax / 2.0, 2)
    sgst = round(total_tax - cgst, 2)
    grand = round(max(0.0, subtotal + cgst + sgst), 2)
    return {
        'subtotal_inr': round(subtotal, 2),
        'cgst_inr': cgst,
        'sgst_inr': sgst,
        'grand_total_inr': grand,
        'lines': prepared,
    }
