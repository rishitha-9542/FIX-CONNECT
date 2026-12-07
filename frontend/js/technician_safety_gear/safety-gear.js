(function () {
  const API_BASE = '/api/safety-gear';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, err) {
    const el = document.getElementById('tsgBanner');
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
    set('kpiIssued', k.issued_kits ?? 0);
    set('kpiCompliant', k.compliant_kits ?? 0);
    set('kpiLockouts', k.active_lockouts ?? 0);
    set('kpiFailed', k.failed_inspections ?? 0);

    const tbody = document.querySelector('#kitsTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.kits || []).forEach((kit) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${kit.kit_ref}</td>
        <td>Tech #${kit.technician_id}</td>
        <td>${kit.insulated_gloves_grade}</td>
        <td>${kit.voltage_tester_serial}</td>
        <td>${kit.calibration_expiry}</td>
        <td><strong>${kit.status}</strong></td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await api('/overview');
      render(data);
    } catch (err) {
      showStatus(`Failed to load safety gear: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('kitForm');
    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        try {
          const kit = await api('/kits', {
            method: 'POST',
            body: JSON.stringify({
              technician_id: Number(fd.get('technician_id')),
              voltage_tester_serial: fd.get('voltage_tester_serial'),
              insulated_gloves_grade: fd.get('insulated_gloves_grade'),
              calibration_expiry: fd.get('calibration_expiry'),
            }),
          });
          showStatus(`Issued ${kit.kit_ref}`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }
    refresh();
  });
})();
