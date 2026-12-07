(function () {
  const API_BASE = '/api/catalog-v2';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, err) {
    const el = document.getElementById('catBanner');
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
    set('kpiPackages', k.active_packages ?? 0);
    set('kpiBundles', k.active_bundles ?? 0);
    set('kpiOrders', k.bundle_orders ?? 0);
    set('kpiSavings', `\u20b9${Number(k.total_savings_inr || 0).toFixed(2)}`);

    const tbody = document.querySelector('#packagesTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.packages || []).forEach((p) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${p.package_code}</td>
        <td>${p.device_category}</td>
        <td>${p.package_name}</td>
        <td>\u20b9${Number(p.base_rate_inr).toFixed(2)}</td>
        <td>\u20b9${Number(p.inspection_fee_inr).toFixed(2)}</td>
        <td>${p.warranty_days}d</td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await api('/overview');
      render(data);
    } catch (err) {
      showStatus(`Failed to load catalog: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('pkgForm');
    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        try {
          const pkg = await api('/packages', {
            method: 'POST',
            body: JSON.stringify({
              device_category: fd.get('device_category'),
              package_name: fd.get('package_name'),
              base_rate_inr: Number(fd.get('base_rate_inr')),
              inspection_fee_inr: Number(fd.get('inspection_fee_inr')),
            }),
          });
          showStatus(`Added ${pkg.package_code}`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }
    refresh();
  });
})();
