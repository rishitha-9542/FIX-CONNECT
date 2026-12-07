(function () {
  const API_BASE = '/api/technician-rewards';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, err) {
    const el = document.getElementById('trwBanner');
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
    set('kpiTiers', k.active_tiers ?? 0);
    set('kpiBadges', k.badges_awarded ?? 0);
    set('kpiPending', k.eligible_payouts ?? 0);
    set('kpiBonus', `\u20b9${Number(k.bonus_committed_inr || 0).toFixed(2)}`);

    const tbody = document.querySelector('#payoutsTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.payouts || []).forEach((p) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${p.payout_ref}</td>
        <td>Tech #${p.technician_id}</td>
        <td>${p.month_tag}</td>
        <td>\u20b9${Number(p.bonus_inr).toFixed(2)}</td>
        <td><strong>${p.status}</strong></td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await api('/overview');
      render(data);
    } catch (err) {
      showStatus(`Failed to load rewards: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('evalMilestoneForm');
    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        try {
          const res = await api('/evaluate', {
            method: 'POST',
            body: JSON.stringify({
              technician_id: Number(fd.get('technician_id')),
              month_tag: fd.get('month_tag'),
              completed_jobs: Number(fd.get('completed_jobs')),
              avg_rating: Number(fd.get('avg_rating')),
              rework_rate_pct: Number(fd.get('rework_rate_pct')),
              streak_days: Number(fd.get('streak_days')),
            }),
          });
          showStatus(res.payout ? `Qualified for \u20b9${res.payout.bonus_inr}!` : 'Snapshot logged (no tier matched)', false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }
    refresh();
  });
})();
