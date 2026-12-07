(function () {
  const API_BASE = '/api/alert-routing';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, err) {
    const el = document.getElementById('alrBanner');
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
    set('kpiShifts', k.active_oncall_shifts ?? 0);
    set('kpiOpen', k.open_incidents ?? 0);
    set('kpiSev1', k.sev1_incidents ?? 0);

    const tbody = document.querySelector('#incidentsTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.incidents || []).forEach((i) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${i.incident_ref}</td>
        <td>${i.severity}</td>
        <td>${i.assigned_engineer || '-'}</td>
        <td>${i.summary}</td>
        <td><strong>${i.status}</strong></td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await api('/overview');
      render(data);
    } catch (err) {
      showStatus(`Failed to load alert routing: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('incidentForm');
    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        try {
          const res = await api('/incidents', {
            method: 'POST',
            body: JSON.stringify({
              policy_id: Number(fd.get('policy_id')),
              summary: fd.get('summary'),
            }),
          });
          showStatus(`Paged ${res.incident.assigned_engineer} via ${res.page.channel}`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }
    refresh();
  });
})();
