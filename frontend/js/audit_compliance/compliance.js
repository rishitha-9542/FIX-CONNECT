(function () {
  const API_BASE = '/api/audit-compliance';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, err) {
    const el = document.getElementById('audBanner');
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
    set('kpiPolicies', k.active_policies ?? 0);
    set('kpiConsents', k.consent_receipts ?? 0);
    set('kpiDsars', k.open_dsar_requests ?? 0);
    set('kpiRedacted', k.total_records_redacted ?? 0);

    const tbody = document.querySelector('#dsarTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.dsars || []).forEach((d) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${d.request_ref}</td>
        <td>#${d.user_id}</td>
        <td>${d.request_type}</td>
        <td><strong>${d.status}</strong></td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await api('/overview');
      render(data);
    } catch (err) {
      showStatus(`Failed to load compliance console: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('policyForm');
    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        try {
          const pol = await api('/policies', {
            method: 'POST',
            body: JSON.stringify({
              data_category: fd.get('data_category'),
              retention_days: Number(fd.get('retention_days')),
              purge_action: fd.get('purge_action'),
            }),
          });
          showStatus(`Saved policy ${pol.policy_code}`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }
    refresh();
  });
})();
