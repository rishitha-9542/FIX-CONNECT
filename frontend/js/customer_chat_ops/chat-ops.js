(function () {
  const API_BASE = '/api/chat-ops';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, isErr) {
    const node = document.getElementById('chatBanner');
    if (!node) return;
    node.textContent = msg;
    node.style.color = isErr ? '#b91c1c' : '#15803d';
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
      const n = document.getElementById(id);
      if (n) n.textContent = String(v);
    };
    set('kpiOpen', k.open_threads ?? 0);
    set('kpiEscalated', k.escalated_threads ?? 0);
    set('kpiResolved', k.resolved_threads ?? 0);
    set('kpiReplies', k.canned_templates ?? 0);

    const tbody = document.querySelector('#threadsTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.threads || []).forEach((t) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${t.thread_ref}</td>
        <td>#${t.booking_id}</td>
        <td>#${t.customer_id}</td>
        <td>${t.priority}</td>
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
      showStatus(`Load error: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const threadForm = document.getElementById('threadForm');
    if (threadForm) {
      threadForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(threadForm);
        try {
          const thr = await api('/threads', {
            method: 'POST',
            body: JSON.stringify({
              booking_id: Number(fd.get('booking_id')),
              customer_id: Number(fd.get('customer_id')),
              priority: fd.get('priority'),
            }),
          });
          showStatus(`Opened ${thr.thread_ref}`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }

    const msgForm = document.getElementById('msgForm');
    if (msgForm) {
      msgForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(msgForm);
        const threadId = Number(fd.get('thread_id'));
        try {
          const msg = await api(`/threads/${threadId}/messages`, {
            method: 'POST',
            body: JSON.stringify({
              sender_role: 'CUSTOMER',
              sender_id: 1,
              body_text: fd.get('body_text'),
            }),
          });
          showStatus(`Sent ${msg.message_ref} (redacted=${msg.redacted_pii})`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }

    refresh();
  });
})();
