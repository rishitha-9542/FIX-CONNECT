(function () {
  const API_BASE = '/api/zone-expansion';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, err) {
    const el = document.getElementById('zxpBanner');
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
    set('kpiPins', k.candidate_pincodes ?? 0);
    set('kpiReady', k.ready_to_launch ?? 0);
    set('kpiLive', k.live_zones ?? 0);
    set('kpiBudget', `\u20b9${Number(k.approved_budget_inr || 0).toFixed(2)}`);

    const tbody = document.querySelector('#pincodesTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.pincodes || []).forEach((p) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${p.pincode}</td>
        <td>${p.city_name}</td>
        <td>${p.tier_class}</td>
        <td>${p.waitlist_signups}</td>
        <td>${p.verified_tech_supply}</td>
        <td>${p.feasibility_score}</td>
        <td><strong>${p.launch_stage}</strong></td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await api('/overview');
      render(data);
    } catch (err) {
      showStatus(`Failed to load expansion funnel: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('pincodeForm');
    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        try {
          const pin = await api('/pincodes', {
            method: 'POST',
            body: JSON.stringify({
              pincode: fd.get('pincode'),
              city_name: fd.get('city_name'),
              tier_class: fd.get('tier_class'),
              waitlist_signups: Number(fd.get('waitlist_signups')),
              verified_tech_supply: Number(fd.get('verified_tech_supply')),
            }),
          });
          showStatus(`Scored ${pin.pincode}: ${pin.launch_stage}`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }
    refresh();
  });
})();
