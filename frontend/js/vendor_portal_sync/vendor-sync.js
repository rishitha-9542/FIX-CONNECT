(function () {
  const API_BASE = '/api/vendor-sync';

  function headers() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showBanner(text, isErr) {
    const el = document.getElementById('vendorBanner');
    if (!el) return;
    el.textContent = text;
    el.style.color = isErr ? '#b91c1c' : '#15803d';
  }

  async function req(path, opts = {}) {
    const res = await fetch(`${API_BASE}${path}`, {
      ...opts,
      headers: { ...headers(), ...(opts.headers || {}) },
    });
    const body = await res.json();
    if (!res.ok) throw new Error(body.message || body.error || `HTTP ${res.status}`);
    return body.data;
  }

  function render(data) {
    const k = data.kpis || {};
    const set = (id, v) => {
      const n = document.getElementById(id);
      if (n) n.textContent = String(v);
    };
    set('kpiSkus', k.active_skus ?? 0);
    set('kpiUnits', k.total_units_available ?? 0);
    set('kpiResv', k.active_reservations ?? 0);
    set('kpiHeld', k.held_invoices ?? 0);

    const tbody = document.querySelector('#matchesTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.three_way_matches || []).forEach((m) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${m.match_ref}</td>
        <td>${m.po_number}</td>
        <td>\u20b9${Number(m.po_amount_inr).toFixed(2)}</td>
        <td>\u20b9${Number(m.grn_amount_inr).toFixed(2)}</td>
        <td>\u20b9${Number(m.invoice_amount_inr).toFixed(2)}</td>
        <td>\u20b9${Number(m.variance_inr).toFixed(2)}</td>
        <td><strong>${m.match_status}</strong></td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function loadOverview() {
    try {
      const data = await req('/overview');
      render(data);
    } catch (err) {
      showBanner(`Unable to load vendor sync overview: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const catalogForm = document.getElementById('catalogForm');
    if (catalogForm) {
      catalogForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(catalogForm);
        try {
          const item = await req('/catalog', {
            method: 'POST',
            body: JSON.stringify({
              sku_code: fd.get('sku_code'),
              vendor_name: fd.get('vendor_name'),
              part_name: fd.get('part_name'),
              device_category: fd.get('device_category'),
              unit_cost_inr: Number(fd.get('unit_cost_inr')),
              available_qty: Number(fd.get('available_qty')),
            }),
          });
          showBanner(`Synced SKU ${item.sku_code}`, false);
          await loadOverview();
        } catch (err) {
          showBanner(err.message, true);
        }
      });
    }

    const matchForm = document.getElementById('matchForm');
    if (matchForm) {
      matchForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(matchForm);
        try {
          const res = await req('/three-way-match', {
            method: 'POST',
            body: JSON.stringify({
              po_number: fd.get('po_number'),
              po_amount_inr: Number(fd.get('po_amount_inr')),
              grn_amount_inr: Number(fd.get('grn_amount_inr')),
              invoice_amount_inr: Number(fd.get('invoice_amount_inr')),
            }),
          });
          showBanner(`Match result: ${res.audit.match_status}`, false);
          await loadOverview();
        } catch (err) {
          showBanner(err.message, true);
        }
      });
    }

    loadOverview();
  });
})();
