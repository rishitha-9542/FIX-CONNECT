(function () {
  const API_BASE = '/api/escalation-desk';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, err) {
    const el = document.getElementById('escBanner');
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
    set('kpiOpen', k.open_grievances ?? 0);
    set('kpiP1', k.p1_tickets ?? 0);
    set('kpiGoodwill', `\u20b9${Number(k.goodwill_disbursed_inr || 0).toFixed(2)}`);
    set('kpiNotices', k.pending_regulatory_notices ?? 0);

    const tbody = document.querySelector('#ticketsTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.tickets || []).forEach((t) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${t.ticket_ref}</td>
        <td>#${t.booking_id}</td>
        <td>${t.channel}</td>
        <td>${t.severity}</td>
        <td>${t.summary}</td>
        <td><strong>${t.status}</strong></td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await api('/overview');
      render(data);
    } catch (err) {
      showStatus(`Failed to load escalation desk: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('ticketForm');
    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        try {
          const t = await api('/tickets', {
            method: 'POST',
            body: JSON.stringify({
              booking_id: Number(fd.get('booking_id')),
              customer_id: Number(fd.get('customer_id')),
              channel: fd.get('channel'),
              severity: fd.get('severity'),
              summary: fd.get('summary'),
            }),
          });
          showStatus(`Filed ${t.ticket_ref}`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }
    refresh();
  });
})();
