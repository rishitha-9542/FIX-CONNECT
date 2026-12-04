/**
 * FIXCONNECT - Statutory GST Tax Invoice & Warranty Certificate Generator (frontend/js/invoice-generator.js)
 * Hydrates official GST breakdowns from /api/pricing/gst-invoice/<booking_id>
 * and renders printable invoices & 30-day warranty certificates.
 * STRICT ZERO EXTERNAL API DEPENDENCY.
 */

class InvoiceGenerator {
  static getApiBaseUrl() {
    if (typeof window === 'undefined') return 'http://127.0.0.1:5000/api';
    const origin = window.location.origin;
    if (!origin || origin === 'null' || window.location.protocol === 'file:') {
      return 'http://127.0.0.1:5000/api';
    }
    if (origin.includes('localhost') || origin.includes('127.0.0.1')) {
      return `${origin}/api`;
    }
    return '/api';
  }

  static escapeHtml(value) {
    return String(value ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  static roundNum(n) {
    return Math.round(Number(n || 0) * 100) / 100;
  }

  static async fetchBookingInvoice(bookingId, stateCode = '37') {
    const token = (typeof sessionStorage !== 'undefined')
      ? sessionStorage.getItem('fixconnect_access_token')
      : null;
    const headers = {
      'Accept': 'application/json',
      ...(token ? { 'Authorization': `Bearer ${token}` } : {})
    };
    const url = `${this.getApiBaseUrl()}/pricing/gst-invoice/${encodeURIComponent(bookingId)}?state_code=${encodeURIComponent(stateCode)}`;
    const resp = await fetch(url, { headers, credentials: 'include' });
    const payload = await resp.json().catch(() => ({}));
    if (!resp.ok || !payload.data) {
      throw new Error(payload.message || `Failed to load invoice (${resp.status})`);
    }
    return payload.data;
  }

  static generateInvoiceHtml(data = {}) {
    const e = this.escapeHtml;
    const custName = e(data.customer_name || 'Valued Customer');
    const custAddress = e(data.customer_address || 'Vijayawada - 520010');
    const bookingId = e(data.booking_id || 'BK-8021');
    const invNumber = e(data.invoice_number || `INV-${data.booking_id || 'BK-8021'}`);
    const invDate = e(data.invoice_date || new Date().toLocaleDateString('en-IN'));
    const techName = e(data.technician_name || 'Assigned Engineer');
    const device = e(data.device || 'Appliance Repair');
    const gstin = e(data.gstin || '37AAACF1234F1Z5');
    const sacCode = e(data.sac_code || '998717');
    const warrantyEligible = data.warranty_eligible !== false;

    const items = Array.isArray(data.items) && data.items.length ? data.items : [
      { desc: 'Doorstep Diagnostic Inspection Fee (Fixed Rule)', qty: 1, rate: 199.0, amount: 199.0 }
    ];

    const tb = data.tax_breakdown || null;
    let subtotal, cgst, sgst, igst, isIntraState, inspectionCredit, grandTotal;

    if (tb) {
      isIntraState = tb.is_intra_state !== false;
      subtotal = this.roundNum(tb.is_deferred ? tb.inspection_fee_base : tb.taxable_base_value);
      cgst = this.roundNum(tb.cgst_amount);
      sgst = this.roundNum(tb.sgst_amount);
      igst = this.roundNum(tb.igst_amount);
      inspectionCredit = this.roundNum(tb.inspection_fee_credit_applied);
      grandTotal = this.roundNum(tb.grand_total);
    } else {
      isIntraState = true;
      subtotal = this.roundNum(items.reduce((sum, it) => sum + Number(it.amount || 0), 0));
      cgst = this.roundNum(subtotal * 0.09);
      sgst = this.roundNum(subtotal * 0.09);
      igst = 0;
      inspectionCredit = 0;
      grandTotal = this.roundNum(subtotal + cgst + sgst);
    }

    const taxRows = isIntraState
      ? `
        <tr>
          <td colspan="3" class="text-end">CGST (9.0%):</td>
          <td class="text-end font-monospace">₹${cgst.toFixed(2)}</td>
        </tr>
        <tr>
          <td colspan="3" class="text-end">SGST (9.0%):</td>
          <td class="text-end font-monospace">₹${sgst.toFixed(2)}</td>
        </tr>`
      : `
        <tr>
          <td colspan="3" class="text-end">IGST (18.0%):</td>
          <td class="text-end font-monospace">₹${igst.toFixed(2)}</td>
        </tr>`;

    const creditRow = inspectionCredit > 0
      ? `
        <tr>
          <td colspan="3" class="text-end text-success">Inspection Fee Credit Applied:</td>
          <td class="text-end font-monospace text-success">-₹${inspectionCredit.toFixed(2)}</td>
        </tr>`
      : '';

    return `
      <!DOCTYPE html>
      <html lang="en">
      <head>
        <meta charset="UTF-8">
        <title>FixConnect Tax Invoice - ${invNumber}</title>
        <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css">
        <style>
          body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #f8fafc; padding: 24px; color: #1e293b; }
          .invoice-box { max-width: 800px; margin: auto; padding: 32px; border: 1px solid #e2e8f0; background: #ffffff; border-radius: 12px; box-shadow: 0 4px 16px rgba(0,0,0,0.06); }
          .badge-warranty { background-color: #ecfdf5; color: #065f46; border: 1px solid #a7f3d0; padding: 6px 12px; border-radius: 6px; font-weight: 600; }
        </style>
      </head>
      <body>
        <div class="invoice-box">
          <div class="d-flex justify-content-between align-items-start border-bottom pb-3 mb-4">
            <div>
              <h3 class="fw-bold text-primary mb-1">FixConnect Technologies</h3>
              <p class="small text-muted mb-0">
                Doorstep Electronics Repair Platform • Vijayawada Metro<br>
                GSTIN: ${gstin} • SAC: ${sacCode} • Zero Booking Fee Promise
              </p>
            </div>
            <div class="text-end">
              <h5 class="fw-bold mb-0">TAX INVOICE</h5>
              <div class="font-monospace text-muted small">${invNumber}</div>
              <div class="small text-secondary">Date: ${invDate}</div>
            </div>
          </div>

          <div class="row g-3 mb-4">
            <div class="col-sm-6">
              <h6 class="text-uppercase text-muted fw-bold" style="font-size: 0.75rem;">Billed To:</h6>
              <div class="fw-bold text-dark">${custName}</div>
              <div class="small text-secondary">${custAddress}</div>
              <div class="small text-muted">Booking Reference: ${bookingId}</div>
            </div>
            <div class="col-sm-6 text-sm-end">
              <h6 class="text-uppercase text-muted fw-bold" style="font-size: 0.75rem;">Service Engineer:</h6>
              <div class="fw-bold text-dark">${techName}</div>
              <div class="small text-secondary">Appliance: ${device}</div>
              ${warrantyEligible ? `
              <div class="badge-warranty mt-2 d-inline-block">
                30-Day Service Warranty Guaranteed
              </div>` : ''}
            </div>
          </div>

          <table class="table table-bordered table-striped mb-4">
            <thead class="table-light">
              <tr>
                <th>Description</th>
                <th class="text-center" style="width: 80px;">Qty</th>
                <th class="text-end" style="width: 140px;">Rate (₹)</th>
                <th class="text-end" style="width: 140px;">Amount (₹)</th>
              </tr>
            </thead>
            <tbody>
              ${items.map(it => `
                <tr>
                  <td>${e(it.desc)}</td>
                  <td class="text-center font-monospace">${Number(it.qty || 1)}</td>
                  <td class="text-end font-monospace">${Number(it.rate || 0).toFixed(2)}</td>
                  <td class="text-end font-monospace fw-bold">${Number(it.amount || 0).toFixed(2)}</td>
                </tr>
              `).join('')}
            </tbody>
            <tfoot>
              <tr>
                <td colspan="3" class="text-end fw-bold">Taxable Value (Excl. GST):</td>
                <td class="text-end font-monospace">₹${subtotal.toFixed(2)}</td>
              </tr>
              ${taxRows}
              ${creditRow}
              <tr class="table-primary">
                <td colspan="3" class="text-end fw-bold fs-6">Grand Total (Incl. GST):</td>
                <td class="text-end font-monospace fw-bold fs-6 text-primary">₹${grandTotal.toFixed(2)}</td>
              </tr>
            </tfoot>
          </table>

          <div class="p-3 bg-light rounded small border">
            <strong class="text-dark d-block mb-1">FixConnect 30-Day Warranty Terms:</strong>
            This invoice serves as your official 30-day warranty certificate. If the identical symptom recurs within 30 days of this date, FixConnect guarantees a 100% free doorstep re-inspection and labor re-work with zero visit fees.
          </div>

          <div class="text-center mt-4 d-print-none">
            <button class="btn btn-primary px-4 py-2 me-2" onclick="window.print()">
              <i class="bi bi-printer me-1"></i> Print / Save PDF
            </button>
            <button class="btn btn-outline-secondary px-4 py-2" onclick="window.close()">
              Close Window
            </button>
          </div>
        </div>
      </body>
      </html>
    `;
  }

  static openInvoice(data) {
    const html = this.generateInvoiceHtml(data);
    const win = window.open('', '_blank');
    if (win) {
      win.document.write(html);
      win.document.close();
    }
  }

  static async openBookingInvoice(bookingId, stateCode = '37') {
    const data = await this.fetchBookingInvoice(bookingId, stateCode);
    this.openInvoice(data);
    return data;
  }
}

if (typeof window !== 'undefined') {
  window.FCInvoice = InvoiceGenerator;
}
