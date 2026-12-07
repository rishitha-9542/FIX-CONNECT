(function () {
  const API_BASE = '/api/spare-returns';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, err) {
    const el = document.getElementById('sprBanner');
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
    set('kpiRmas', k.total_rmas ?? 0);
    set('kpiCredited', k.credited_rmas ?? 0);
    set('kpiNet', `\u20b9${Number(k.net_credited_inr || 0).toFixed(2)}`);
    set('kpiClaims', k.open_vendor_claims ?? 0);

    const tbody = document.querySelector('#rmaTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.rmas || []).forEach((r) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${r.rma_ref}</td>
        <td>Tech #${r.technician_id}</td>
        <td>${r.sku_code}</td>
        <td>${r.qty_returned}</td>
        <td>${r.return_reason}</td>
        <td><strong>${r.status}</strong></td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await api('/overview');
      render(data);
    } catch (err) {
      showStatus(`Failed to load spare returns: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('rmaForm');
    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        try {
          const rma = await api('/rmas', {
            method: 'POST',
            body: JSON.stringify({
              technician_id: Number(fd.get('technician_id')),
              sku_code: fd.get('sku_code'),
              qty_returned: Number(fd.get('qty_returned')),
              original_unit_cost_inr: Number(fd.get('original_unit_cost_inr')),
              return_reason: fd.get('return_reason'),
            }),
          });
          showStatus(`Created ${rma.rma_ref}`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }
    refresh();
  });
})();
