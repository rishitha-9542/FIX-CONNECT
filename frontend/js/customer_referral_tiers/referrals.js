(function () {
  const API_BASE = '/api/referral-tiers';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, err) {
    const el = document.getElementById('crtBanner');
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
    set('kpiLinks', k.referral_links ?? 0);
    set('kpiVerified', k.verified_referrals ?? 0);
    set('kpiDisbursed', `\u20b9${Number(k.rewards_disbursed_inr || 0).toFixed(2)}`);

    const tbody = document.querySelector('#linksTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.links || []).forEach((l) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td><strong>${l.referral_code}</strong></td>
        <td>#${l.referrer_customer_id}</td>
        <td>${l.tier_code}</td>
        <td>${l.verified_count}</td>
        <td>\u20b9${Number(l.total_earned_inr).toFixed(2)}</td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await api('/overview');
      render(data);
    } catch (err) {
      showStatus(`Failed to load referral tiers: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('linkForm');
    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        try {
          const link = await api('/links', {
            method: 'POST',
            body: JSON.stringify({ customer_id: Number(fd.get('customer_id')) }),
          });
          showStatus(`Active referral code: ${link.referral_code}`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }
    refresh();
  });
})();
