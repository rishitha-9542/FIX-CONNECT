(function () {
  const API_BASE = '/api/b2c-invoices';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, err) {
    const el = document.getElementById('invBanner');
    if (!el) return;
    el.textContent = msg;
    el.style.color = err ? '#b91c1c' : '#15803d';
  }

  async function api(path, opts = {}) {
    const res = await fetch(`${API_BASE}${path}`, {
      ...opts,
      headers: { ...authHeaders(), ...(opts.headers || {}) },
    });
    const body = await res.json();
    if (!res.ok) throw new Error(body.message || body.error || `HTTP ${res.status}`);
    return body.data;
  }

  function render(data) {
    const k = data.kpis || {};
    const set = (id, v) => {
      const node = document.getElementById(id);
      if (node) node.textContent = String(v);
    };
    set('kpiIssued', k.invoices_issued ?? 0);
    set('kpiBilled', `\u20b9${Number(k.total_billed_inr || 0).toFixed(2)}`);
    set('kpiGst', `\u20b9${Number(k.total_gst_inr || 0).toFixed(2)}`);
    set('kpiCredits', `\u20b9${Number(k.credit_notes_inr || 0).toFixed(2)}`);

    const tbody = document.querySelector('#invoicesTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.invoices || []).forEach((i) => {
      const gst = Number(i.cgst_inr || 0) + Number(i.sgst_inr || 0);
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${i.invoice_number}</td>
        <td>#${i.booking_id}</td>
        <td>${i.place_of_supply_state}</td>
        <td>\u20b9${Number(i.subtotal_inr).toFixed(2)}</td>
        <td>\u20b9${gst.toFixed(2)}</td>
        <td><strong>\u20b9${Number(i.grand_total_inr).toFixed(2)}</strong></td>
        <td>${i.status}</td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await api('/overview');
      render(data);
    } catch (err) {
      showStatus(`Failed to load invoices: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('invoiceForm');
    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        try {
          const res = await api('/generate', {
            method: 'POST',
            body: JSON.stringify({
              booking_id: Number(fd.get('booking_id')),
              customer_id: Number(fd.get('customer_id')),
              place_of_supply_state: fd.get('place_of_supply_state'),
              lines: [
                { line_type: 'LABOR', description: 'Appliance repair labor', unit_price_inr: Number(fd.get('labor_inr')), qty: 1, tax_rate_pct: 18 },
                { line_type: 'INSPECTION_FEE', description: 'Doorstep inspection fee', unit_price_inr: Number(fd.get('inspection_inr')), qty: 1, tax_rate_pct: 18 },
              ],
            }),
          });
          showStatus(`Issued ${res.invoice.invoice_number}`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }
    refresh();
  });
})();
