/**
 * FIXCONNECT - Client-Side Tax Invoice & Warranty Certificate Generator (frontend/js/invoice-generator.js)
 * Generates official GST tax invoices and 30-day warranty certificates.
 * STRICT ZERO EXTERNAL API DEPENDENCY.
 */

class InvoiceGenerator {
  static generateInvoiceHtml(data) {
    const custName = data.customer_name || 'Valued Customer';
    const bookingId = data.booking_id || 'BK-8021';
    const invNumber = data.invoice_number || `INV-${bookingId}-${Date.now().toString().slice(-4)}`;
    const invDate = data.invoice_date || new Date().toLocaleDateString('en-IN');
    const techName = data.technician_name || 'Ravi Kumar';
    const device = data.device || 'Samsung Front Load Washing Machine';

    const items = data.items || [
      { desc: 'Doorstep Diagnostic Inspection Fee (Fixed Rule)', qty: 1, rate: 199.0, amount: 199.0 },
      { desc: 'OEM Certified Dual Solenoid Intake Valve (VAL-WM-SOL-220)', qty: 1, rate: 1250.0, amount: 1250.0 },
      { desc: 'Disassembly, Fitting & Pressure Calibration Labor', qty: 1, rate: 550.0, amount: 550.0 }
    ];

    const subtotal = items.reduce((sum, it) => sum + it.amount, 0);
    const cgst = roundNum(subtotal * 0.09);
    const sgst = roundNum(subtotal * 0.09);
    const totalGst = roundNum(cgst + sgst);
    const grandTotal = roundNum(subtotal + totalGst);

    function roundNum(n) { return Math.round(n * 100) / 100; }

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
                GSTIN: 37AAECF1234F1Z9 • Zero Booking Fee Promise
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
              <div class="small text-secondary">Benz Circle, Vijayawada - 520010</div>
              <div class="small text-muted">Booking Reference: ${bookingId}</div>
            </div>
            <div class="col-sm-6 text-sm-end">
              <h6 class="text-uppercase text-muted fw-bold" style="font-size: 0.75rem;">Service Engineer:</h6>
              <div class="fw-bold text-dark">${techName}</div>
              <div class="small text-secondary">Appliance: ${device}</div>
              <div class="badge-warranty mt-2 d-inline-block">
                30-Day Service Warranty Guaranteed
              </div>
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
                  <td>${it.desc}</td>
                  <td class="text-center font-monospace">${it.qty}</td>
                  <td class="text-end font-monospace">${it.rate.toFixed(2)}</td>
                  <td class="text-end font-monospace fw-bold">${it.amount.toFixed(2)}</td>
                </tr>
              `).join('')}
            </tbody>
            <tfoot>
              <tr>
                <td colspan="3" class="text-end fw-bold">Taxable Subtotal:</td>
                <td class="text-end font-monospace">₹${subtotal.toFixed(2)}</td>
              </tr>
              <tr>
                <td colspan="3" class="text-end">CGST (9.0%):</td>
                <td class="text-end font-monospace">₹${cgst.toFixed(2)}</td>
              </tr>
              <tr>
                <td colspan="3" class="text-end">SGST (9.0%):</td>
                <td class="text-end font-monospace">₹${sgst.toFixed(2)}</td>
              </tr>
              <tr class="table-primary">
                <td colspan="3" class="text-end fw-bold fs-6">Grand Total:</td>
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
}

window.FCInvoice = InvoiceGenerator;
