(function () {
  const API_BASE = '/api/pricing-rules';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, isError) {
    const el = document.getElementById('pricingBanner');
    if (!el) return;
    el.textContent = msg;
    el.style.color = isError ? '#b91c1c' : '#15803d';
  }

  async function apiCall(path, options = {}) {
    const res = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers: { ...authHeaders(), ...(options.headers || {}) },
    });
    const payload = await res.json();
    if (!res.ok) {
      throw new Error(payload.message || payload.error || `HTTP ${res.status}`);
    }
    return payload.data;
  }

  function renderOverview(data) {
    const k = data.kpis || {};
    const set = (id, text) => {
      const node = document.getElementById(id);
      if (node) node.textContent = text;
    };
    set('kpiRules', String(k.active_rules ?? 0));
    set('kpiVouchers', String(k.active_vouchers ?? 0));
    set('kpiMultiplier', `${Number(k.avg_applied_multiplier || 1).toFixed(3)}x`);
    set('kpiRebates', `\u20b9${Number(k.total_rebates_granted_inr || 0).toFixed(2)}`);

    const tbody = document.querySelector('#quotesTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.quotes || []).forEach((q) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${q.quote_ref}</td>
        <td>${q.zone_code}</td>
        <td>${q.device_category}</td>
        <td>${Number(q.applied_multiplier).toFixed(3)}x</td>
        <td>\u20b9${Number(q.inspection_fee_inr).toFixed(2)}</td>
        <td>\u20b9${Number(q.rebate_inr).toFixed(2)}</td>
        <td><strong>\u20b9${Number(q.final_estimate_inr).toFixed(2)}</strong></td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await apiCall('/overview');
      renderOverview(data);
    } catch (err) {
      showStatus(`Failed to load pricing rules: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const ruleForm = document.getElementById('ruleForm');
    if (ruleForm) {
      ruleForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(ruleForm);
        try {
          const rule = await apiCall('/rules', {
            method: 'POST',
            body: JSON.stringify({
              zone_code: fd.get('zone_code'),
              device_category: fd.get('device_category'),
              season_tag: fd.get('season_tag'),
              time_band: fd.get('time_band'),
              multiplier: Number(fd.get('multiplier')),
              flat_rebate_inr: Number(fd.get('flat_rebate_inr')),
            }),
          });
          showStatus(`Saved rule ${rule.rule_code}`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }

    const simForm = document.getElementById('simulateForm');
    if (simForm) {
      simForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(simForm);
        try {
          const res = await apiCall('/simulate', {
            method: 'POST',
            body: JSON.stringify({
              zone_code: fd.get('zone_code'),
              device_category: fd.get('device_category'),
              base_labor_inr: Number(fd.get('base_labor_inr')),
              voucher_code: fd.get('voucher_code'),
            }),
          });
          const b = res.breakdown;
          const box = document.getElementById('simBreakdownBox');
          if (box) {
            box.textContent = `Booking Fee: \u20b9${b.booking_fee_inr} | Inspection: \u20b9${b.inspection_fee_inr} | Final: \u20b9${b.final_estimate_inr}`;
          }
          showStatus(`Simulated ${res.simulation.quote_ref}`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }

    refresh();
  });
})();
