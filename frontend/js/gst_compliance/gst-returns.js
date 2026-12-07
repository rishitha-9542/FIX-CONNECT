/**
 * FIXCONNECT - Admin GST Returns & E-Invoice Controller
 */

(function () {
  const esc = (val) => {
    const str = val === null || val === undefined ? '' : String(val);
    return str
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  };

  async function refreshGstDashboard(period = '2026-12') {
    const tbody = document.getElementById('gcInvoicesTbody');
    if (!tbody) return;

    try {
      const res = await FCAPI.get('/gst-compliance/overview', { filing_period: period });
      const d = res?.data || {};
      document.getElementById('gcKpiCount').textContent = d.issued_invoices_count ?? 0;
      document.getElementById('gcKpiGross').textContent = Number(d.gross_output_tax_inr || 0).toFixed(2);
      document.getElementById('gcKpiItc').textContent = Number(d.eligible_itc_inr || 0).toFixed(2);
      document.getElementById('gcKpiNet').textContent = Number(d.net_cash_payable_inr || 0).toFixed(2);

      const invoices = d.invoices || [];
      if (!invoices.length) {
        tbody.innerHTML = '<tr><td colspan="8" class="text-center py-4 text-muted">No GST invoices issued for this period yet.</td></tr>';
        return;
      }

      tbody.innerHTML = invoices.map((inv) => `
        <tr>
          <td class="font-monospace fw-bold text-primary">${esc(inv.invoice_number)}</td>
          <td>${esc(inv.booking_id)}</td>
          <td><span class="badge bg-light text-dark border">${esc(inv.supply_category)}</span></td>
          <td>INR ${Number(inv.taxable_value_inr || 0).toFixed(2)}</td>
          <td>INR ${Number(inv.cgst_inr || 0).toFixed(2)} / ${Number(inv.sgst_inr || 0).toFixed(2)}</td>
          <td>INR ${Number(inv.igst_inr || 0).toFixed(2)}</td>
          <td class="fw-bold">INR ${Number(inv.total_invoice_inr || 0).toFixed(2)}</td>
          <td><span class="badge bg-success-subtle text-success">${esc(inv.status)}</span></td>
        </tr>
      `).join('');
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="8" class="text-center py-4 text-danger">${esc(err.message || 'Failed to load GST ledger')}</td></tr>`;
    }
  }

  document.addEventListener('DOMContentLoaded', async () => {
    const form = document.getElementById('gcIssueInvoiceForm');
    if (!form) return;
    const auth = await FixConnectApi.auth.requireAuth('ADMIN');
    if (!auth) return;

    await refreshGstDashboard('2026-12');

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const period = document.getElementById('gcPeriod')?.value.trim() || '2026-12';
      try {
        await FCAPI.post('/gst-compliance/invoices', {
          booking_id: document.getElementById('gcBookingId')?.value.trim(),
          filing_period: period,
          taxable_value_inr: Number(document.getElementById('gcTaxable')?.value || 0),
          recipient_state_code: document.getElementById('gcRecState')?.value.trim() || '37',
          hsn_sac_code: document.getElementById('gcHsn')?.value.trim() || '998717',
        });
        FCUtils.showToast('GST E-Invoice & IRN generated', 'success');
        await refreshGstDashboard(period);
      } catch (err) {
        FCUtils.showToast(err.message || 'Invoice creation failed', 'danger');
      }
    });

    document.getElementById('gcCompileBatchBtn')?.addEventListener('click', async () => {
      const period = document.getElementById('gcBatchPeriod')?.value.trim() || '2026-12';
      try {
        const res = await FCAPI.post('/gst-compliance/gstr1/compile', { filing_period: period });
        const b = res?.data || {};
        document.getElementById('gcBatchResultBox').innerHTML = `
          <strong>Batch ${esc(b.batch_ref)} (${esc(b.status)}):</strong> ${esc(b.invoice_count)} invoices compiled, Taxable INR ${Number(b.total_taxable_inr || 0).toFixed(2)}.
          <div class="font-monospace small mt-1">Checksum: ${esc(b.return_checksum)}</div>
        `;
        await refreshGstDashboard(period);
      } catch (err) {
        FCUtils.showToast(err.message || 'Batch compile failed', 'danger');
      }
    });
  });
})();
