(function () {
  const API_BASE = '/api/support-qa';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, err) {
    const el = document.getElementById('cqaBanner');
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
    set('kpiRubrics', k.active_rubrics ?? 0);
    set('kpiAudits', k.audits_completed ?? 0);
    set('kpiAvg', Number(k.avg_qa_score || 0).toFixed(1));
    set('kpiCoaching', k.open_coaching_items ?? 0);

    const tbody = document.querySelector('#auditsTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.audits || []).forEach((a) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${a.audit_ref}</td>
        <td>Agent #${a.agent_id}</td>
        <td>${a.ticket_ref}</td>
        <td>${a.weighted_score}</td>
        <td><strong>${a.passed ? 'PASS' : 'COACH'}</strong></td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await api('/overview');
      render(data);
    } catch (err) {
      showStatus(`Failed to load support QA: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('auditForm');
    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        try {
          const res = await api('/audits', {
            method: 'POST',
            body: JSON.stringify({
              rubric_id: Number(fd.get('rubric_id')),
              agent_id: Number(fd.get('agent_id')),
              ticket_ref: fd.get('ticket_ref'),
              empathy_score: Number(fd.get('empathy_score')),
              policy_score: Number(fd.get('policy_score')),
              resolution_score: Number(fd.get('resolution_score')),
            }),
          });
          showStatus(`Graded ${res.audit.audit_ref}: ${res.audit.weighted_score}`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }
    refresh();
  });
})();
