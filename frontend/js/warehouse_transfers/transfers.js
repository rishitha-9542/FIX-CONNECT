(function () {
  const API_BASE = '/api/warehouse-transfers';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, err) {
    const el = document.getElementById('whtBanner');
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
    set('kpiRows', k.hub_sku_rows ?? 0);
    set('kpiLow', k.low_stock_alerts ?? 0);
    set('kpiTransit', k.in_transit_orders ?? 0);
    set('kpiDisc', k.discrepancy_orders ?? 0);

    const tbody = document.querySelector('#transfersTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.transfers || []).forEach((t) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${t.transfer_ref}</td>
        <td>${t.source_hub_code}</td>
        <td>${t.dest_hub_code}</td>
        <td>${t.sku_code}</td>
        <td>${t.qty_requested}</td>
        <td><strong>${t.status}</strong></td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await api('/overview');
      render(data);
    } catch (err) {
      showStatus(`Failed to load transfers: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('transferForm');
    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        try {
          const res = await api('/dispatch', {
            method: 'POST',
            body: JSON.stringify({
              source_hub_code: fd.get('source_hub_code'),
              dest_hub_code: fd.get('dest_hub_code'),
              sku_code: fd.get('sku_code'),
              qty_requested: Number(fd.get('qty_requested')),
            }),
          });
          showStatus(`Dispatched ${res.gatepass.gatepass_no}`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }
    refresh();
  });
})();
