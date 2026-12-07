(function () {
  const API_BASE = '/api/service-checklists';

  function getAuth() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showBanner(msg, err) {
    const node = document.getElementById('chkBanner');
    if (!node) return;
    node.textContent = msg;
    node.style.color = err ? '#b91c1c' : '#15803d';
  }

  async function api(path, opts = {}) {
    const res = await fetch(`${API_BASE}${path}`, {
      ...opts,
      headers: { ...getAuth(), ...(opts.headers || {}) },
    });
    const body = await res.json();
    if (!res.ok) throw new Error(body.message || body.error || `HTTP ${res.status}`);
    return body.data;
  }

  function render(data) {
    const k = data.kpis || {};
    const set = (id, v) => {
      const el = document.getElementById(id);
      if (el) el.textContent = String(v);
    };
    set('kpiTemplates', k.active_templates ?? 0);
    set('kpiExecs', k.total_executions ?? 0);
    set('kpiSigned', k.signed_off_jobs ?? 0);
    set('kpiFailed', k.safety_failures ?? 0);

    const tbody = document.querySelector('#execTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.executions || []).forEach((e) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${e.execution_ref}</td>
        <td>#${e.booking_id}</td>
        <td>Tech #${e.technician_id}</td>
        <td>${e.completed_steps} / ${e.total_steps}</td>
        <td>${e.safety_passed ? 'OK' : 'FAIL'}</td>
        <td><strong>${e.status}</strong></td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await api('/overview');
      render(data);
    } catch (err) {
      showBanner(`Unable to load checklists: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const startForm = document.getElementById('startExecForm');
    if (startForm) {
      startForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(startForm);
        try {
          const exe = await api('/executions', {
            method: 'POST',
            body: JSON.stringify({
              booking_id: Number(fd.get('booking_id')),
              technician_id: Number(fd.get('technician_id')),
              template_id: Number(fd.get('template_id')),
              customer_signoff_pin: fd.get('customer_signoff_pin'),
            }),
          });
          showBanner(`Started ${exe.execution_ref}`, false);
          await refresh();
        } catch (err) {
          showBanner(err.message, true);
        }
      });
    }

    const stepForm = document.getElementById('stepForm');
    if (stepForm) {
      stepForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(stepForm);
        const execId = Number(fd.get('execution_id'));
        try {
          const res = await api(`/executions/${execId}/steps`, {
            method: 'POST',
            body: JSON.stringify({
              step_id: Number(fd.get('step_id')),
              measured_value: fd.get('measured_value'),
              passed: fd.get('passed') === 'true',
            }),
          });
          showBanner(`Execution status: ${res.execution.status}`, false);
          await refresh();
        } catch (err) {
          showBanner(err.message, true);
        }
      });
    }

    refresh();
  });
})();
