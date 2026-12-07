(function () {
  const API_BASE = '/api/amc-renewals';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, err) {
    const el = document.getElementById('amcBanner');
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
    set('kpiRules', k.active_rules ?? 0);
    set('kpiExpiring', k.expiring_candidates ?? 0);
    set('kpiQuotes', k.quotes_sent ?? 0);
    set('kpiRevenue', `\u20b9${Number(k.converted_revenue_inr || 0).toFixed(2)}`);

    const tbody = document.querySelector('#candsTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.candidates || []).forEach((c) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${c.candidate_ref}</td>
        <td>${c.contract_ref}</td>
        <td>${c.appliance_count}</td>
        <td>${c.days_to_expiry}d</td>
        <td>\u20b9${Number(c.base_renewal_inr).toFixed(2)}</td>
        <td><strong>${c.status}</strong></td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await api('/overview');
      render(data);
    } catch (err) {
      showStatus(`Failed to load renewals: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('candForm');
    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        try {
          const cand = await api('/candidates', {
            method: 'POST',
            body: JSON.stringify({
              customer_id: Number(fd.get('customer_id')),
              contract_ref: fd.get('contract_ref'),
              appliance_count: Number(fd.get('appliance_count')),
              days_to_expiry: Number(fd.get('days_to_expiry')),
              base_renewal_inr: Number(fd.get('base_renewal_inr')),
            }),
          });
          showStatus(`Registered ${cand.candidate_ref}`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }
    refresh();
  });
})();
