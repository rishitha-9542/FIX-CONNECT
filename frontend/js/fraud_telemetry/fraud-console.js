(function () {
  const API_BASE = '/api/fraud-telemetry';

  function getHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function setStatus(msg, isErr) {
    const node = document.getElementById('fraudBanner');
    if (!node) return;
    node.textContent = msg;
    node.style.color = isErr ? '#b91c1c' : '#15803d';
  }

  async function api(path, opts = {}) {
    const res = await fetch(`${API_BASE}${path}`, {
      ...opts,
      headers: { ...getHeaders(), ...(opts.headers || {}) },
    });
    const body = await res.json();
    if (!res.ok) throw new Error(body.message || body.error || `HTTP ${res.status}`);
    return body.data;
  }

  function renderOverview(data) {
    const k = data.kpis || {};
    const set = (id, v) => {
      const el = document.getElementById(id);
      if (el) el.textContent = String(v);
    };
    set('kpiRules', k.active_rules ?? 0);
    set('kpiSignals', k.open_signals ?? 0);
    set('kpiDevices', k.blocked_devices ?? 0);
    set('kpiHeldAmt', `\u20b9${Number(k.held_amount_inr || 0).toFixed(2)}`);

    const tbody = document.querySelector('#signalsTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.signals || []).forEach((s) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${s.signal_ref}</td>
        <td>${s.entity_type} #${s.entity_id}</td>
        <td>${s.signal_code}</td>
        <td>${s.severity_score}</td>
        <td><strong>${s.status}</strong></td>
        <td>
          <button type="button" data-id="${s.id}" data-status="CLEARED">Clear</button>
          <button type="button" data-id="${s.id}" data-status="CONFIRMED_FRAUD">Confirm</button>
        </td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await api('/overview');
      renderOverview(data);
    } catch (err) {
      setStatus(`Failed to load telemetry: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const ruleForm = document.getElementById('velocityRuleForm');
    if (ruleForm) {
      ruleForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(ruleForm);
        try {
          const rule = await api('/rules', {
            method: 'POST',
            body: JSON.stringify({
              entity_scope: fd.get('entity_scope'),
              metric_name: fd.get('metric_name'),
              max_events_per_hour: Number(fd.get('max_events_per_hour')),
              risk_weight: Number(fd.get('risk_weight')),
              action_on_breach: fd.get('action_on_breach'),
            }),
          });
          setStatus(`Saved rule ${rule.rule_code}`, false);
          await refresh();
        } catch (err) {
          setStatus(err.message, true);
        }
      });
    }

    const evalForm = document.getElementById('evaluateForm');
    if (evalForm) {
      evalForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(evalForm);
        try {
          const res = await api('/evaluate', {
            method: 'POST',
            body: JSON.stringify({
              entity_type: fd.get('entity_type'),
              entity_id: Number(fd.get('entity_id')),
              metric_name: fd.get('metric_name'),
              events_in_window: Number(fd.get('events_in_window')),
              payout_amount_inr: Number(fd.get('payout_amount_inr')),
            }),
          });
          setStatus(`Score=${res.scoring.risk_score} (${res.scoring.decision})`, false);
          await refresh();
        } catch (err) {
          setStatus(err.message, true);
        }
      });
    }

    const tbody = document.querySelector('#signalsTable tbody');
    if (tbody) {
      tbody.addEventListener('click', async (e) => {
        const btn = e.target.closest('button[data-status]');
        if (!btn) return;
        try {
          await api(`/signals/${btn.getAttribute('data-id')}/resolve`, {
            method: 'POST',
            body: JSON.stringify({ status: btn.getAttribute('data-status') }),
          });
          await refresh();
        } catch (err) {
          setStatus(err.message, true);
        }
      });
    }

    refresh();
  });
})();
