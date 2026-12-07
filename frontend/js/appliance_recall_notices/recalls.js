(function () {
  const API_BASE = '/api/recall-notices';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, err) {
    const el = document.getElementById('recBanner');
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
    set('kpiBulletins', k.active_bulletins ?? 0);
    set('kpiAffected', k.affected_assets ?? 0);
    set('kpiRemedied', k.remedied_units ?? 0);
    set('kpiClaims', `\u20b9${Number(k.oem_claims_inr || 0).toFixed(2)}`);

    const tbody = document.querySelector('#bulletinsTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.bulletins || []).forEach((b) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${b.bulletin_code}</td>
        <td>${b.manufacturer}</td>
        <td>${b.device_category}</td>
        <td>${b.serial_prefix}</td>
        <td>${b.defect_hazard}</td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await api('/overview');
      render(data);
    } catch (err) {
      showStatus(`Failed to load recall bulletins: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('matchForm');
    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        try {
          const res = await api('/match', {
            method: 'POST',
            body: JSON.stringify({
              customer_id: Number(fd.get('customer_id')),
              serial_number: fd.get('serial_number'),
            }),
          });
          showStatus(res.recalled ? `Matched ${res.bulletin.bulletin_code} (free remedy eligible)` : 'No recall active for this serial', false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }
    refresh();
  });
})();
