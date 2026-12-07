(function () {
  const API_BASE = '/api/webhook-dispatch';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, err) {
    const el = document.getElementById('whkBanner');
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
    set('kpiEndpoints', k.active_endpoints ?? 0);
    set('kpiDelivered', k.delivered_events ?? 0);
    set('kpiRetry', k.retry_scheduled ?? 0);
    set('kpiDlq', k.dead_letter_queue ?? 0);

    const tbody = document.querySelector('#deliveriesTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.deliveries || []).forEach((d) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${d.delivery_ref}</td>
        <td>${d.event_topic}</td>
        <td>${d.attempt_count}</td>
        <td>${d.next_retry_seconds}s</td>
        <td><strong>${d.status}</strong></td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await api('/overview');
      render(data);
    } catch (err) {
      showStatus(`Failed to load webhook dispatch: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('endpointForm');
    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        try {
          const ep = await api('/endpoints', {
            method: 'POST',
            body: JSON.stringify({
              partner_name: fd.get('partner_name'),
              target_url: fd.get('target_url'),
              event_topic: fd.get('event_topic'),
            }),
          });
          showStatus(`Registered ${ep.endpoint_ref}`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }
    refresh();
  });
})();
