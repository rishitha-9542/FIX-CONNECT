(function () {
  const API_BASE = '/api/appointment-reminders';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, err) {
    const el = document.getElementById('armBanner');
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
    set('kpiRules', k.active_cadence_rules ?? 0);
    set('kpiDispatched', k.dispatched_reminders ?? 0);
    set('kpiDeferred', k.deferred_quiet_hours ?? 0);
    set('kpiConfirmed', k.customer_confirmed ?? 0);

    const tbody = document.querySelector('#jobsTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.jobs || []).forEach((j) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${j.job_ref}</td>
        <td>#${j.booking_id}</td>
        <td>${j.channel_used}</td>
        <td>${j.scheduled_hour_ist}:00</td>
        <td><strong>${j.status}</strong></td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await api('/overview');
      render(data);
    } catch (err) {
      showStatus(`Failed to load reminders: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('dispatchForm');
    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        try {
          const job = await api('/dispatch', {
            method: 'POST',
            body: JSON.stringify({
              booking_id: Number(fd.get('booking_id')),
              customer_id: Number(fd.get('customer_id')),
              rule_id: Number(fd.get('rule_id')),
              current_hour_ist: Number(fd.get('current_hour_ist')),
            }),
          });
          showStatus(`${job.job_ref} -> ${job.status} (${job.channel_used})`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }
    refresh();
  });
})();
