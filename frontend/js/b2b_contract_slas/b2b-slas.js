(function () {
  const API_BASE = '/api/b2b-slas';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, err) {
    const el = document.getElementById('bcsBanner');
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
    set('kpiContracts', k.active_contracts ?? 0);
    set('kpiScorecards', k.scorecards_computed ?? 0);
    set('kpiBreached', k.breached_months ?? 0);
    set('kpiCredits', `\u20b9${Number(k.sla_credits_issued_inr || 0).toFixed(2)}`);

    const tbody = document.querySelector('#scorecardsTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.scorecards || []).forEach((s) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${s.scorecard_ref}</td>
        <td>${s.month_tag}</td>
        <td>${s.total_tickets}</td>
        <td>${s.breached_tickets}</td>
        <td>${s.achieved_uptime_pct}%</td>
        <td><strong>${s.sla_status}</strong></td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await api('/overview');
      render(data);
    } catch (err) {
      showStatus(`Failed to load B2B SLAs: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('slaForm');
    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        try {
          const pol = await api('/policies', {
            method: 'POST',
            body: JSON.stringify({
              account_name: fd.get('account_name'),
              monthly_retainer_inr: Number(fd.get('monthly_retainer_inr')),
              uptime_target_pct: Number(fd.get('uptime_target_pct')),
            }),
          });
          showStatus(`Activated ${pol.policy_code}`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }
    refresh();
  });
})();
