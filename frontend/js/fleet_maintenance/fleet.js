(function () {
  const API_BASE = '/api/fleet-maintenance';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, err) {
    const el = document.getElementById('fleetBanner');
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
    set('kpiFleet', k.fleet_size ?? 0);
    set('kpiGrounded', k.grounded_vehicles ?? 0);
    set('kpiEv', `\u20b9${Number(k.ev_reimbursed_inr || 0).toFixed(2)}`);
    set('kpiSpend', `\u20b9${Number(k.maintenance_spend_inr || 0).toFixed(2)}`);

    const tbody = document.querySelector('#fleetTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.vehicles || []).forEach((v) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${v.vehicle_reg}</td>
        <td>Tech #${v.technician_id}</td>
        <td>${v.vehicle_type}</td>
        <td>${v.odometer_km} km</td>
        <td>${v.insurance_expiry}</td>
        <td><strong>${v.compliance_status}</strong></td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await api('/overview');
      render(data);
    } catch (err) {
      showStatus(`Failed to load fleet: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('vehicleForm');
    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        try {
          const v = await api('/vehicles', {
            method: 'POST',
            body: JSON.stringify({
              vehicle_reg: fd.get('vehicle_reg'),
              technician_id: Number(fd.get('technician_id')),
              vehicle_type: fd.get('vehicle_type'),
              odometer_km: Number(fd.get('odometer_km')),
              insurance_expiry: fd.get('insurance_expiry'),
            }),
          });
          showStatus(`Registered ${v.vehicle_reg} (${v.compliance_status})`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }
    refresh();
  });
})();
