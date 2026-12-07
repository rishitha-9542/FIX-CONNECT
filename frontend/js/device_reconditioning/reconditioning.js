(function () {
  const API_BASE = '/api/device-reconditioning';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, err) {
    const el = document.getElementById('drcBanner');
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
    set('kpiIntake', k.intake_units ?? 0);
    set('kpiCertified', k.certified_resale ?? 0);
    set('kpiScrap', k.scrapped_units ?? 0);
    set('kpiListings', k.published_listings ?? 0);

    const tbody = document.querySelector('#unitsTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.units || []).forEach((u) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${u.unit_ref}</td>
        <td>${u.brand_model}</td>
        <td>${u.serial_number}</td>
        <td><strong>${u.stage}</strong></td>
        <td>${u.grade || '-'}</td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await api('/overview');
      render(data);
    } catch (err) {
      showStatus(`Failed to load reconditioning desk: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('intakeForm');
    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        try {
          const unit = await api('/intake', {
            method: 'POST',
            body: JSON.stringify({
              device_category: fd.get('device_category'),
              brand_model: fd.get('brand_model'),
              serial_number: fd.get('serial_number'),
              acquisition_cost_inr: Number(fd.get('acquisition_cost_inr')),
            }),
          });
          showStatus(`Checked in ${unit.unit_ref}`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }
    refresh();
  });
})();
