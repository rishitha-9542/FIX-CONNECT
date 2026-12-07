(function () {
  const API_BASE = '/api/settlement-disputes';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, err) {
    const el = document.getElementById('sdpBanner');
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
    set('kpiOpen', k.open_disputes ?? 0);
    set('kpiApproved', k.approved_credits ?? 0);
    set('kpiRejected', k.rejected_disputes ?? 0);
    set('kpiCredited', `\u20b9${Number(k.total_credited_inr || 0).toFixed(2)}`);

    const tbody = document.querySelector('#disputesTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.tickets || []).forEach((t) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${t.ticket_ref}</td>
        <td>Tech #${t.technician_id}</td>
        <td>#${t.booking_id}</td>
        <td>${t.dispute_category}</td>
        <td>\u20b9${Number(t.claimed_amount_inr).toFixed(2)}</td>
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
      showStatus(`Failed to load disputes: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('disputeForm');
    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        try {
          const t = await api('/tickets', {
            method: 'POST',
            body: JSON.stringify({
              technician_id: Number(fd.get('technician_id')),
              booking_id: Number(fd.get('booking_id')),
              dispute_category: fd.get('dispute_category'),
              claimed_amount_inr: Number(fd.get('claimed_amount_inr')),
            }),
          });
          showStatus(`Submitted ${t.ticket_ref}`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }
    refresh();
  });
})();
