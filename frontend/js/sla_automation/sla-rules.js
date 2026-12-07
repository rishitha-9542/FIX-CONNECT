(function () {
  const token =
    typeof sessionStorage !== 'undefined'
      ? sessionStorage.getItem('fixconnect_access_token') || ''
      : '';

  function escapeHtml(value) {
    return String(value ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function showAlert(message, isError = false) {
    const box = document.getElementById('slaAlert');
    if (!box) return;
    box.textContent = message;
    box.className = isError ? 'sla-alert sla-alert-err' : 'sla-alert sla-alert-ok';
    box.style.display = 'block';
  }

  async function apiRequest(url, options = {}) {
    const headers = {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    };
    const response = await fetch(url, {
      ...options,
      headers,
      credentials: 'include',
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok || payload.success === false) {
      throw new Error(payload.message || `Request failed (${response.status})`);
    }
    return payload.data;
  }

  function tierBadge(tier) {
    const t = String(tier || '').toUpperCase();
    if (t === 'L3_CRITICAL_PAGE') {
      return `<span class="sla-badge sla-badge-crit">${escapeHtml(t)}</span>`;
    }
    if (t === 'L2_BREACH') {
      return `<span class="sla-badge sla-badge-breach">${escapeHtml(t)}</span>`;
    }
    return `<span class="sla-badge sla-badge-warn">${escapeHtml(t)}</span>`;
  }

  function statusBadge(status) {
    const s = String(status || '').toUpperCase();
    if (s === 'RESOLVED' || s === 'WAIVED' || s === 'ACTIVE') {
      return `<span class="sla-badge sla-badge-ok">${escapeHtml(s)}</span>`;
    }
    if (s === 'ACKNOWLEDGED') {
      return `<span class="sla-badge sla-badge-warn">${escapeHtml(s)}</span>`;
    }
    if (s === 'OPEN') {
      return `<span class="sla-badge sla-badge-crit">${escapeHtml(s)}</span>`;
    }
    return `<span class="sla-badge sla-badge-muted">${escapeHtml(s)}</span>`;
  }

  async function loadAnalytics() {
    const data = await apiRequest('/api/sla-automation/analytics/compliance');
    const comp = data.compliance || {};
    const rulesSum = data.rules_summary || {};
    const monSum = data.monitor_incidents_summary || {};

    document.getElementById('kpiCompliancePct').textContent = `${comp.compliance_pct ?? 100}%`;
    document.getElementById('kpiActiveRules').textContent = String(rulesSum.active_rules ?? 0);
    document.getElementById('kpiActiveEscalations').textContent = String(comp.active_escalations ?? 0);
    document.getElementById('kpiWaivedBreaches').textContent = String(comp.waived_breaches ?? 0);
    document.getElementById('kpiVoucherLiability').textContent = `INR ${Number(comp.voucher_liability_inr || 0).toFixed(2)}`;
    document.getElementById('kpiMonitorOpen').textContent = String(monSum.open_breach_incidents ?? 0);
  }

  async function loadRules() {
    const metric = document.getElementById('filterRuleMetric')?.value || '';
    const active = document.getElementById('filterRuleActive')?.value || '';
    const params = new URLSearchParams();
    if (metric) params.set('metric_type', metric);
    if (active) params.set('active', active);
    const qs = params.toString();
    const data = await apiRequest(`/api/sla-automation/rules${qs ? `?${qs}` : ''}`);
    renderRules(data.rules || []);
  }

  function renderRules(rules) {
    const tbody = document.getElementById('rulesTableBody');
    if (!tbody) return;
    if (!rules.length) {
      tbody.innerHTML = '<tr><td colspan="7" class="sla-muted">No SLA policy rules found.</td></tr>';
      return;
    }
    tbody.innerHTML = rules
      .map(
        (r) => `
      <tr>
        <td>
          <strong>${escapeHtml(r.rule_code)}</strong>
          <div class="sla-muted">${escapeHtml(r.name)}</div>
        </td>
        <td>
          <div>${escapeHtml(r.metric_type)}</div>
          <div class="sla-muted">${escapeHtml(r.city_scope)} / ${escapeHtml(r.appliance_category_scope)}</div>
        </td>
        <td>
          <code>${escapeHtml(r.warn_threshold)} / ${escapeHtml(r.breach_threshold)} / ${escapeHtml(r.critical_threshold)}</code>
        </td>
        <td>${escapeHtml(r.escalation_target_role)}</td>
        <td>
          <div>INR ${escapeHtml(Number(r.auto_voucher_inr || 0).toFixed(2))}</div>
          <div class="sla-muted">${escapeHtml(r.cooldown_minutes)}m cooldown</div>
        </td>
        <td>${statusBadge(r.active ? 'ACTIVE' : 'INACTIVE')}</td>
        <td>
          <div class="sla-actions-inline">
            <button type="button" class="sla-btn sla-btn-sm" data-toggle-rule="${escapeHtml(r.id)}">
              ${r.active ? 'Disable' : 'Enable'}
            </button>
            <button type="button" class="sla-btn sla-btn-sm" data-prefill-eval="${escapeHtml(r.metric_type)}">
              Test
            </button>
          </div>
        </td>
      </tr>`
      )
      .join('');
  }

  async function loadEscalations() {
    const status = document.getElementById('filterEscStatus')?.value || '';
    const tier = document.getElementById('filterEscTier')?.value || '';
    const params = new URLSearchParams();
    if (status) params.set('status', status);
    if (tier) params.set('tier_triggered', tier);
    const qs = params.toString();
    const data = await apiRequest(`/api/sla-automation/escalations${qs ? `?${qs}` : ''}`);
    renderEscalations(data.escalations || []);
  }

  function renderEscalations(items) {
    const tbody = document.getElementById('escalationsTableBody');
    if (!tbody) return;
    if (!items.length) {
      tbody.innerHTML = '<tr><td colspan="7" class="sla-muted">No escalation events recorded.</td></tr>';
      return;
    }
    tbody.innerHTML = items
      .map(
        (ev) => `
      <tr>
        <td><code>${escapeHtml(ev.escalation_ref)}</code></td>
        <td>
          <strong>${escapeHtml(ev.booking_id)}</strong>
          <div class="sla-muted">${escapeHtml(ev.rule_code || '')} (${escapeHtml(ev.metric_type || '')})</div>
        </td>
        <td>${escapeHtml(ev.observed_value)}</td>
        <td>
          ${tierBadge(ev.tier_triggered)}
          <div class="sla-muted">${escapeHtml(ev.target_channel)}</div>
        </td>
        <td>INR ${escapeHtml(Number(ev.auto_voucher_issued_inr || 0).toFixed(2))}</td>
        <td>${statusBadge(ev.status)}</td>
        <td>
          <div class="sla-actions-inline">
            ${ev.status === 'OPEN' ? `<button type="button" class="sla-btn sla-btn-sm" data-ack-esc="${escapeHtml(ev.id)}">Ack</button>` : ''}
            ${ev.status === 'OPEN' || ev.status === 'ACKNOWLEDGED' ? `
              <button type="button" class="sla-btn sla-btn-sm sla-btn-success" data-resolve-esc="${escapeHtml(ev.id)}">Resolve</button>
              <button type="button" class="sla-btn sla-btn-sm sla-btn-warning" data-select-waive="${escapeHtml(ev.id)}">Waive</button>
            ` : ''}
            ${ev.status === 'WAIVED' ? `<button type="button" class="sla-btn sla-btn-sm sla-btn-danger" data-rollback-esc="${escapeHtml(ev.id)}">Rollback</button>` : ''}
          </div>
        </td>
      </tr>`
      )
      .join('');
  }

  async function loadWaivers() {
    const data = await apiRequest('/api/sla-automation/waivers');
    const waivers = data.waivers || [];
    const tbody = document.getElementById('waiversTableBody');
    if (!tbody) return;
    if (!waivers.length) {
      tbody.innerHTML = '<tr><td colspan="5" class="sla-muted">No breach waivers recorded yet.</td></tr>';
      return;
    }
    tbody.innerHTML = waivers
      .map(
        (w) => `
      <tr>
        <td><code>${escapeHtml(w.waiver_ref)}</code></td>
        <td>
          <strong>${escapeHtml(w.escalation_ref || `#${w.escalation_id}`)}</strong>
          <div class="sla-muted">${escapeHtml(w.booking_id || '')}</div>
        </td>
        <td>
          <div>${escapeHtml(w.reason_code)}</div>
          <div class="sla-muted">${escapeHtml(w.justification)}</div>
        </td>
        <td>${w.rolled_back ? '<span class="sla-badge sla-badge-muted">ROLLED_BACK</span>' : '<span class="sla-badge sla-badge-ok">ACTIVE</span>'}</td>
        <td>
          ${!w.rolled_back ? `<button type="button" class="sla-btn sla-btn-sm sla-btn-danger" data-rollback-waiver="${escapeHtml(w.id)}">Rollback</button>` : '<span class="sla-muted">-</span>'}
        </td>
      </tr>`
      )
      .join('');
  }

  async function refreshAll() {
    try {
      await Promise.all([loadAnalytics(), loadRules(), loadEscalations(), loadWaivers()]);
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    document.getElementById('btnRefreshAll')?.addEventListener('click', refreshAll);

    document.getElementById('btnSyncMonitor')?.addEventListener('click', async () => {
      try {
        const res = await apiRequest('/api/sla-automation/sync-monitor-incidents', {
          method: 'POST',
          body: JSON.stringify({ limit: 50 }),
        });
        showAlert(
          `Scanned ${res.incidents_scanned} monitor incidents: ${res.escalations_created} created, ${res.deduplicated} deduplicated.`,
          false
        );
        await refreshAll();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('createRuleForm')?.addEventListener('submit', async (event) => {
      event.preventDefault();
      try {
        const payload = {
          rule_code: document.getElementById('ruleCode').value.trim(),
          name: document.getElementById('ruleName').value.trim(),
          metric_type: document.getElementById('ruleMetricType').value,
          escalation_target_role: document.getElementById('ruleTargetRole').value,
          city_scope: document.getElementById('ruleCityScope').value.trim() || 'ALL',
          appliance_category_scope: document.getElementById('ruleCategoryScope').value.trim() || 'ALL',
          warn_threshold: Number(document.getElementById('ruleWarn').value),
          breach_threshold: Number(document.getElementById('ruleBreach').value),
          critical_threshold: Number(document.getElementById('ruleCritical').value),
          auto_voucher_inr: Number(document.getElementById('ruleVoucher').value || 0),
          cooldown_minutes: Number(document.getElementById('ruleCooldown').value || 30),
        };
        const created = await apiRequest('/api/sla-automation/rules', {
          method: 'POST',
          body: JSON.stringify(payload),
        });
        showAlert(`Created rule ${created.rule_code}`, false);
        event.target.reset();
        document.getElementById('ruleCityScope').value = 'ALL';
        document.getElementById('ruleCategoryScope').value = 'ALL';
        await refreshAll();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('evaluateMetricForm')?.addEventListener('submit', async (event) => {
      event.preventDefault();
      try {
        const techRaw = document.getElementById('evalTechId').value.trim();
        const payload = {
          metric_type: document.getElementById('evalMetricType').value,
          booking_id: document.getElementById('evalBookingId').value.trim(),
          observed_value: Number(document.getElementById('evalObservedValue').value),
          technician_id: techRaw ? Number(techRaw) : null,
          city: document.getElementById('evalCity').value.trim() || null,
          appliance_category: document.getElementById('evalCategory').value.trim() || null,
          notes: document.getElementById('evalNotes').value.trim() || null,
        };
        const result = await apiRequest('/api/sla-automation/evaluate', {
          method: 'POST',
          body: JSON.stringify(payload),
        });
        const box = document.getElementById('evalResultBox');
        if (box) {
          box.style.display = 'block';
          box.textContent = JSON.stringify(result, null, 2);
        }
        showAlert(
          result.created_new_event
            ? `Escalation ${result.escalation.escalation_ref} triggered (${result.escalation.tier_triggered})`
            : result.deduplicated
            ? `Deduplicated within cooldown (${result.cooldown_remaining_seconds}s remaining)`
            : 'Observation within SLA thresholds',
          false
        );
        await refreshAll();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('applyWaiverForm')?.addEventListener('submit', async (event) => {
      event.preventDefault();
      try {
        const escId = Number(document.getElementById('waiverEscalationId').value);
        const payload = {
          reason_code: document.getElementById('waiverReasonCode').value,
          justification: document.getElementById('waiverJustification').value.trim(),
        };
        const res = await apiRequest(`/api/sla-automation/escalations/${escId}/waive`, {
          method: 'POST',
          body: JSON.stringify(payload),
        });
        showAlert(`Approved waiver ${res.waiver.waiver_ref}`, false);
        event.target.reset();
        await refreshAll();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('filterRuleMetric')?.addEventListener('change', loadRules);
    document.getElementById('filterRuleActive')?.addEventListener('change', loadRules);
    document.getElementById('filterEscStatus')?.addEventListener('change', loadEscalations);
    document.getElementById('filterEscTier')?.addEventListener('change', loadEscalations);

    document.addEventListener('click', async (event) => {
      const toggleBtn = event.target.closest('button[data-toggle-rule]');
      if (toggleBtn) {
        try {
          const ruleId = toggleBtn.getAttribute('data-toggle-rule');
          const res = await apiRequest(`/api/sla-automation/rules/${encodeURIComponent(ruleId)}/toggle`, {
            method: 'POST',
            body: JSON.stringify({}),
          });
          showAlert(`Rule ${res.rule_code} is now ${res.active ? 'ACTIVE' : 'INACTIVE'}`, false);
          await refreshAll();
        } catch (err) {
          showAlert(err.message, true);
        }
        return;
      }

      const prefillBtn = event.target.closest('button[data-prefill-eval]');
      if (prefillBtn) {
        const metricSelect = document.getElementById('evalMetricType');
        if (metricSelect) metricSelect.value = prefillBtn.getAttribute('data-prefill-eval');
        return;
      }

      const ackBtn = event.target.closest('button[data-ack-esc]');
      if (ackBtn) {
        try {
          const escId = ackBtn.getAttribute('data-ack-esc');
          await apiRequest(`/api/sla-automation/escalations/${encodeURIComponent(escId)}/acknowledge`, {
            method: 'POST',
            body: JSON.stringify({}),
          });
          showAlert(`Escalation #${escId} acknowledged`, false);
          await refreshAll();
        } catch (err) {
          showAlert(err.message, true);
        }
        return;
      }

      const resBtn = event.target.closest('button[data-resolve-esc]');
      if (resBtn) {
        try {
          const escId = resBtn.getAttribute('data-resolve-esc');
          await apiRequest(`/api/sla-automation/escalations/${encodeURIComponent(escId)}/resolve`, {
            method: 'POST',
            body: JSON.stringify({}),
          });
          showAlert(`Escalation #${escId} resolved`, false);
          await refreshAll();
        } catch (err) {
          showAlert(err.message, true);
        }
        return;
      }

      const selectWaiveBtn = event.target.closest('button[data-select-waive]');
      if (selectWaiveBtn) {
        const input = document.getElementById('waiverEscalationId');
        if (input) {
          input.value = selectWaiveBtn.getAttribute('data-select-waive');
          input.focus();
        }
        return;
      }

      const rbEscBtn = event.target.closest('button[data-rollback-esc]');
      if (rbEscBtn) {
        try {
          const escId = rbEscBtn.getAttribute('data-rollback-esc');
          await apiRequest(`/api/sla-automation/escalations/${encodeURIComponent(escId)}/waiver/rollback`, {
            method: 'POST',
            body: JSON.stringify({ rollback_reason: 'Reversed from SLA admin console' }),
          });
          showAlert(`Waiver rolled back for escalation #${escId}`, false);
          await refreshAll();
        } catch (err) {
          showAlert(err.message, true);
        }
        return;
      }

      const rbWaiverBtn = event.target.closest('button[data-rollback-waiver]');
      if (rbWaiverBtn) {
        try {
          const wId = rbWaiverBtn.getAttribute('data-rollback-waiver');
          await apiRequest(`/api/sla-automation/waivers/${encodeURIComponent(wId)}/rollback`, {
            method: 'POST',
            body: JSON.stringify({ rollback_reason: 'Reversed from SLA waiver log' }),
          });
          showAlert(`Waiver #${wId} rolled back`, false);
          await refreshAll();
        } catch (err) {
          showAlert(err.message, true);
        }
      }
    });

    refreshAll();
  });
})();
