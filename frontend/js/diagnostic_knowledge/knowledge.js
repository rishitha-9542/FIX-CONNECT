(function () {
  const API_BASE = '/api/diagnostic-knowledge';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, err) {
    const el = document.getElementById('dkgBanner');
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
    set('kpiSymptoms', k.symptoms_indexed ?? 0);
    set('kpiHypotheses', k.fault_hypotheses ?? 0);
    set('kpiOutcomes', k.outcomes_logged ?? 0);
    set('kpiFtf', `${k.first_time_fix_rate_pct ?? 100}%`);

    const tbody = document.querySelector('#hypothesesTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.hypotheses || []).forEach((h) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${h.fault_code}</td>
        <td>${h.root_cause}</td>
        <td><strong>${h.recommended_part_sku}</strong></td>
        <td>${h.estimated_labor_mins}m</td>
        <td>${Math.round(Number(h.confidence_prior) * 100)}%</td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await api('/overview');
      render(data);
    } catch (err) {
      showStatus(`Failed to load diagnostic graph: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('lookupForm');
    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        try {
          const rec = await api(`/recommend/${encodeURIComponent(fd.get('symptom_code'))}`);
          const top = (rec.recommendations || [])[0];
          showStatus(
            top ? `Top part: ${top.recommended_part_sku} (${Math.round(top.posterior_confidence * 100)}% confidence)` : 'No matching hypotheses yet',
            false
          );
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }
    refresh();
  });
})();
