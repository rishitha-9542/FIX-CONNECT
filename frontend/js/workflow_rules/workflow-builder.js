(function () {
  const token = sessionStorage.getItem('fixconnect_access_token') || '';

  const OPERATORS = ['eq', 'ne', 'gt', 'gte', 'lt', 'lte', 'in', 'contains'];
  const ACTION_TYPES = [
    'SEND_NOTIFICATION',
    'ASSIGN_PRIORITY_TECH',
    'FLAG_ADMIN_REVIEW',
    'CREATE_ESCALATION_TICKET',
    'APPLY_SURCHARGE_OR_WAIVER',
    'TRIGGER_REORDER_ALERT',
    'DISPATCH_WEBHOOK',
    'SEND_SMS_REMINDER',
    'TAG_ENTITY',
  ];

  const SAMPLE_PAYLOADS = {
    BOOKING_CREATED: {
      booking: {
        city: 'Vijayawada',
        area: 'Benz Circle',
        appliance_category: 'AC',
        urgency: 'EMERGENCY',
        estimated_value: 2450,
      },
      customer: { tier: 'GOLD' },
    },
    ESTIMATE_SUBMITTED: {
      estimate: { total_amount: 6800, parts_count: 3, warranty_eligible: false },
      technician: { rating: 4.9 },
    },
    PAYMENT_FAILED: {
      invoice: { total: 3200, retry_count: 2, payment_method: 'UPI' },
      customer: { phone: '9848011223' },
    },
    WARRANTY_CLAIMED: {
      claim: { days_since_repair: 9, repeat_issue: true, severity: 'HIGH' },
      booking: { city: 'Vijayawada' },
    },
    INVENTORY_LOW: {
      part: { sku: 'CAP-45UF', category: 'HVAC', stock_qty: 2, reorder_level: 10 },
      warehouse: { code: 'VJA-MAIN' },
    },
  };

  let cachedRules = [];

  function escapeHtml(value) {
    return String(value ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function showAlert(message, isError = false) {
    const box = document.getElementById('wflAlert');
    if (!box) return;
    box.textContent = message;
    box.className = isError ? 'fc-alert fc-alert-error' : 'fc-alert fc-alert-success';
    box.style.display = 'block';
  }

  async function apiRequest(url, options = {}) {
    const headers = {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    };
    const response = await fetch(url, { ...options, headers });
    const body = await response.json().catch(() => ({}));
    if (!response.ok || body.success === false) {
      throw new Error(body.message || `Request failed (${response.status})`);
    }
    return body.data;
  }

  function parseScalarInput(raw, op) {
    const text = String(raw ?? '').trim();
    if (op === 'in') {
      return text
        .split(',')
        .map((item) => parseScalarInput(item, 'eq'))
        .filter((item) => item !== '');
    }
    if (text === 'true') return true;
    if (text === 'false') return false;
    if (text === 'null') return null;
    if (['gt', 'gte', 'lt', 'lte'].includes(op) || /^-?\d+(\.\d+)?$/.test(text)) {
      const num = Number(text);
      if (!Number.isNaN(num) && text !== '') return num;
    }
    return text;
  }

  function formatValueForInput(val, op) {
    if (op === 'in' && Array.isArray(val)) {
      return val.join(', ');
    }
    if (val === null) return 'null';
    return String(val ?? '');
  }

  function addConditionRow(preset = { field: 'booking.city', op: 'eq', value: 'Vijayawada' }) {
    const container = document.getElementById('conditionsContainer');
    if (!container) return;

    const row = document.createElement('div');
    row.className = 'wfl-condition-row';
    row.style.cssText = 'display:grid; grid-template-columns: 1.4fr 0.8fr 1.2fr auto; gap:8px; margin-bottom:8px; align-items:center;';

    const opOptions = OPERATORS.map(
      (op) => `<option value="${op}" ${preset.op === op ? 'selected' : ''}>${op}</option>`
    ).join('');

    row.innerHTML = `
      <input type="text" class="wfl-cond-field" placeholder="booking.city" value="${escapeHtml(preset.field || '')}" required />
      <select class="wfl-cond-op">${opOptions}</select>
      <input type="text" class="wfl-cond-value" placeholder="Value (comma-sep for in)" value="${escapeHtml(formatValueForInput(preset.value, preset.op))}" required />
      <button type="button" class="fc-btn fc-btn-sm fc-btn-danger wfl-remove-row">Remove</button>
    `;
    container.appendChild(row);
  }

  function addActionRow(preset = { action_type: 'SEND_NOTIFICATION', delay_minutes: 0, params: { channel: 'ADMIN_ALERT' } }) {
    const container = document.getElementById('actionsContainer');
    if (!container) return;

    const row = document.createElement('div');
    row.className = 'wfl-action-row';
    row.style.cssText = 'display:grid; grid-template-columns: 1.4fr 0.7fr 1.4fr auto; gap:8px; margin-bottom:8px; align-items:center;';

    const actionOptions = ACTION_TYPES.map(
      (act) => `<option value="${act}" ${preset.action_type === act ? 'selected' : ''}>${act}</option>`
    ).join('');

    row.innerHTML = `
      <select class="wfl-act-type">${actionOptions}</select>
      <input type="number" class="wfl-act-delay" min="0" max="43200" value="${escapeHtml(preset.delay_minutes ?? 0)}" title="Delay (minutes)" />
      <input type="text" class="wfl-act-params" placeholder='{"channel":"OPS"}' value="${escapeHtml(JSON.stringify(preset.params || {}))}" />
      <button type="button" class="fc-btn fc-btn-sm fc-btn-danger wfl-remove-row">Remove</button>
    `;
    container.appendChild(row);
  }

  function collectConditions() {
    const rows = Array.from(document.querySelectorAll('#conditionsContainer .wfl-condition-row'));
    return rows.map((row) => {
      const field = row.querySelector('.wfl-cond-field').value.trim();
      const op = row.querySelector('.wfl-cond-op').value;
      const rawVal = row.querySelector('.wfl-cond-value').value;
      return {
        field,
        op,
        value: parseScalarInput(rawVal, op),
      };
    });
  }

  function collectActions() {
    const rows = Array.from(document.querySelectorAll('#actionsContainer .wfl-action-row'));
    return rows.map((row, idx) => {
      const actionType = row.querySelector('.wfl-act-type').value;
      const delayMinutes = Number(row.querySelector('.wfl-act-delay').value || 0);
      const rawParams = row.querySelector('.wfl-act-params').value.trim() || '{}';
      let params;
      try {
        params = JSON.parse(rawParams);
      } catch (_err) {
        throw new Error(`Action step #${idx + 1} params must be valid JSON`);
      }
      return {
        action_type: actionType,
        delay_minutes: delayMinutes,
        params,
      };
    });
  }

  function resetRuleForm() {
    document.getElementById('editingRuleId').value = '';
    document.getElementById('ruleFormTitle').textContent = 'Create Workflow Rule';
    document.getElementById('resetRuleFormBtn').style.display = 'none';
    document.getElementById('ruleCode').value = '';
    document.getElementById('ruleName').value = '';
    document.getElementById('rulePriority').value = '100';
    document.getElementById('ruleTriggerEvent').value = 'BOOKING_CREATED';
    document.getElementById('ruleStopOnMatch').checked = false;
    document.getElementById('ruleDryRunOnly').checked = false;
    document.getElementById('ruleActive').checked = true;

    document.getElementById('conditionsContainer').innerHTML = '';
    document.getElementById('actionsContainer').innerHTML = '';
    addConditionRow();
    addActionRow();
  }

  function loadRuleIntoForm(rule) {
    document.getElementById('editingRuleId').value = String(rule.id);
    document.getElementById('ruleFormTitle').textContent = `Edit Rule: ${rule.rule_code}`;
    document.getElementById('resetRuleFormBtn').style.display = 'inline-block';
    document.getElementById('ruleCode').value = rule.rule_code || '';
    document.getElementById('ruleName').value = rule.name || '';
    document.getElementById('rulePriority').value = String(rule.priority ?? 100);
    document.getElementById('ruleTriggerEvent').value = rule.trigger_event || 'BOOKING_CREATED';
    document.getElementById('ruleStopOnMatch').checked = Boolean(rule.stop_on_match);
    document.getElementById('ruleDryRunOnly').checked = Boolean(rule.dry_run_only);
    document.getElementById('ruleActive').checked = Boolean(rule.active);

    const condContainer = document.getElementById('conditionsContainer');
    condContainer.innerHTML = '';
    (rule.condition_tree || []).forEach((pred) => addConditionRow(pred));

    const actContainer = document.getElementById('actionsContainer');
    actContainer.innerHTML = '';
    (rule.action_steps || []).forEach((step) => addActionRow(step));
  }

  function renderRules(rules) {
    cachedRules = rules;
    const tbody = document.getElementById('rulesTableBody');
    if (!tbody) return;

    tbody.innerHTML = rules.length
      ? rules
          .map((r) => {
            const modeBadges = [
              r.stop_on_match ? '<span class="fc-badge">STOP</span>' : '',
              r.dry_run_only ? '<span class="fc-badge">DRY-ONLY</span>' : '',
            ]
              .filter(Boolean)
              .join(' ');
            const statusText = r.active ? 'ACTIVE' : 'PAUSED';
            return `
              <tr>
                <td><strong>${escapeHtml(r.priority)}</strong></td>
                <td><code>${escapeHtml(r.rule_code)}</code></td>
                <td>${escapeHtml(r.name)}</td>
                <td>${escapeHtml(r.trigger_event)}</td>
                <td>${escapeHtml((r.condition_tree || []).length)} cond / ${escapeHtml((r.action_steps || []).length)} act</td>
                <td>${modeBadges || '<span class="text-muted">CASCADE</span>'}</td>
                <td>${escapeHtml(r.execution_count)}</td>
                <td><span class="fc-badge">${escapeHtml(statusText)}</span></td>
                <td>
                  <button type="button" class="fc-btn fc-btn-sm" data-edit-id="${escapeHtml(r.id)}">Edit</button>
                  <button type="button" class="fc-btn fc-btn-sm" data-toggle-id="${escapeHtml(r.id)}">${r.active ? 'Pause' : 'Activate'}</button>
                  <button type="button" class="fc-btn fc-btn-sm fc-btn-danger" data-delete-id="${escapeHtml(r.id)}">Delete</button>
                </td>
              </tr>`;
          })
          .join('')
      : '<tr><td colspan="9">No workflow rules configured yet.</td></tr>';
  }

  function renderRuns(runs) {
    const tbody = document.getElementById('runsTableBody');
    if (!tbody) return;

    tbody.innerHTML = runs.length
      ? runs
          .map(
            (run) => `
          <tr>
            <td><code>${escapeHtml(run.run_ref)}</code></td>
            <td>${escapeHtml(run.rule_code || `#${run.rule_id}`)}</td>
            <td>${escapeHtml(run.trigger_event)}</td>
            <td>${escapeHtml(run.entity_ref)}</td>
            <td>${run.dry_run ? 'Yes' : 'No'}</td>
            <td><span class="fc-badge">${escapeHtml(run.status)}</span></td>
            <td>${escapeHtml(run.duration_ms)} ms</td>
            <td>${escapeHtml((run.actions_dispatched || []).length)}</td>
            <td>${escapeHtml(run.executed_at || '-')}</td>
          </tr>`
          )
          .join('')
      : '<tr><td colspan="9">No execution runs recorded yet.</td></tr>';
  }

  function updateKpis(rules, runs) {
    const activeCount = rules.filter((r) => r.active).length;
    const totalExec = rules.reduce((acc, r) => acc + Number(r.execution_count || 0), 0);
    const dryOnlyCount = rules.filter((r) => r.dry_run_only).length;

    document.getElementById('kpiActiveRules').textContent = String(activeCount);
    document.getElementById('kpiTotalExecutions').textContent = String(totalExec);
    document.getElementById('kpiDryRunRules').textContent = String(dryOnlyCount);
    document.getElementById('kpiTotalRuns').textContent = String(runs.length);
  }

  function renderRunnerResult(result) {
    const box = document.getElementById('runnerResultBox');
    const summary = document.getElementById('runnerResultSummary');
    const details = document.getElementById('runnerResultDetails');
    if (!box || !summary || !details) return;

    box.style.display = 'block';
    const modeLabel = result.dry_run ? 'DRY-RUN SIMULATION' : 'LIVE EXECUTION';
    summary.innerHTML = `
      <span class="fc-badge">${escapeHtml(modeLabel)}</span>
      <strong>Evaluated:</strong> ${escapeHtml(result.evaluated_count)} |
      <strong>Matched:</strong> ${escapeHtml(result.matched_count)} |
      <strong>Executed:</strong> ${escapeHtml(result.executed_count)}
      ${
        result.stopped_early
          ? ` | <span class="fc-badge">Stopped at ${escapeHtml(result.stopped_by_rule_code)}</span>`
          : ''
      }
    `;

    if (!(result.matched_rules || []).length) {
      details.innerHTML = '<p>No active rules matched the provided payload.</p>';
      return;
    }

    details.innerHTML = result.matched_rules
      .map(
        (m) => `
      <div style="border:1px solid #e2e8f0; border-radius:8px; padding:10px; margin-bottom:8px;">
        <div><strong>${escapeHtml(m.rule_code)}</strong> — ${escapeHtml(m.rule_name)} (${escapeHtml(m.status)})</div>
        <div style="font-size:0.85rem; margin-top:4px;">
          Actions: ${
            (m.actions || [])
              .map((a) => `<code>${escapeHtml(a.action_type)} (${escapeHtml(a.execution_mode)})</code>`)
              .join(', ') || 'None'
          }
        </div>
      </div>`
      )
      .join('');
  }

  function loadSamplePayloadForEvent(triggerEvent) {
    const sample = SAMPLE_PAYLOADS[triggerEvent] || SAMPLE_PAYLOADS.BOOKING_CREATED;
    const textarea = document.getElementById('runnerPayloadJson');
    if (textarea) {
      textarea.value = JSON.stringify(sample, null, 2);
    }
  }

  async function refreshDashboard() {
    try {
      const triggerFilter = document.getElementById('filterTriggerSelect')?.value || '';
      const statusFilter = document.getElementById('filterRunStatusSelect')?.value || '';

      const rulesUrl = triggerFilter
        ? `/api/workflow-rules?trigger_event=${encodeURIComponent(triggerFilter)}`
        : '/api/workflow-rules';
      const runsUrl = statusFilter
        ? `/api/workflow-rules/runs?status=${encodeURIComponent(statusFilter)}`
        : '/api/workflow-rules/runs';

      const [rulesData, runsData] = await Promise.all([apiRequest(rulesUrl), apiRequest(runsUrl)]);
      const rules = rulesData.rules || [];
      const runs = runsData.runs || [];

      renderRules(rules);
      renderRuns(runs);
      updateKpis(rules, runs);
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  async function runEvent(mode) {
    const triggerEvent = document.getElementById('runnerTriggerEvent').value;
    const entityRef = document.getElementById('runnerEntityRef').value.trim();
    const rawJson = document.getElementById('runnerPayloadJson').value.trim() || '{}';
    let payload;
    try {
      payload = JSON.parse(rawJson);
    } catch (_err) {
      showAlert('Event payload must be valid JSON.', true);
      return;
    }

    const endpoint = mode === 'simulate' ? '/api/workflow-rules/simulate' : '/api/workflow-rules/dispatch';
    try {
      const result = await apiRequest(endpoint, {
        method: 'POST',
        body: JSON.stringify({
          trigger_event: triggerEvent,
          entity_ref: entityRef,
          payload,
        }),
      });
      renderRunnerResult(result);
      showAlert(
        mode === 'simulate'
          ? `Simulation finished: ${result.matched_count} rule(s) matched (counters unchanged).`
          : `Live dispatch finished: ${result.executed_count} rule(s) executed.`
      );
      await refreshDashboard();
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  function bindEvents() {
    document.getElementById('addConditionBtn')?.addEventListener('click', () => addConditionRow());
    document.getElementById('addActionBtn')?.addEventListener('click', () => addActionRow());
    document.getElementById('resetRuleFormBtn')?.addEventListener('click', resetRuleForm);

    document.getElementById('workflowRuleForm')?.addEventListener('click', (evt) => {
      const removeBtn = evt.target.closest('.wfl-remove-row');
      if (removeBtn) {
        removeBtn.parentElement?.remove();
      }
    });

    document.getElementById('workflowRuleForm')?.addEventListener('submit', async (evt) => {
      evt.preventDefault();
      try {
        const editingId = document.getElementById('editingRuleId').value.trim();
        const body = {
          name: document.getElementById('ruleName').value.trim(),
          trigger_event: document.getElementById('ruleTriggerEvent').value,
          priority: Number(document.getElementById('rulePriority').value),
          stop_on_match: document.getElementById('ruleStopOnMatch').checked,
          dry_run_only: document.getElementById('ruleDryRunOnly').checked,
          active: document.getElementById('ruleActive').checked,
          condition_tree: collectConditions(),
          action_steps: collectActions(),
        };
        const code = document.getElementById('ruleCode').value.trim();
        if (code) body.rule_code = code;

        if (editingId) {
          const updated = await apiRequest(`/api/workflow-rules/${encodeURIComponent(editingId)}`, {
            method: 'PUT',
            body: JSON.stringify(body),
          });
          showAlert(`Rule ${updated.rule_code} updated.`);
        } else {
          const created = await apiRequest('/api/workflow-rules', {
            method: 'POST',
            body: JSON.stringify(body),
          });
          showAlert(`Rule ${created.rule_code} created.`);
        }
        resetRuleForm();
        await refreshDashboard();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('rulesTableBody')?.addEventListener('click', async (evt) => {
      const editBtn = evt.target.closest('button[data-edit-id]');
      if (editBtn) {
        const rule = cachedRules.find((r) => String(r.id) === editBtn.dataset.editId);
        if (rule) loadRuleIntoForm(rule);
        return;
      }

      const toggleBtn = evt.target.closest('button[data-toggle-id]');
      if (toggleBtn) {
        try {
          const res = await apiRequest(`/api/workflow-rules/${encodeURIComponent(toggleBtn.dataset.toggleId)}/toggle`, {
            method: 'POST',
          });
          showAlert(`Rule ${res.rule_code} is now ${res.active ? 'ACTIVE' : 'PAUSED'}.`);
          await refreshDashboard();
        } catch (err) {
          showAlert(err.message, true);
        }
        return;
      }

      const delBtn = evt.target.closest('button[data-delete-id]');
      if (delBtn) {
        try {
          const res = await apiRequest(`/api/workflow-rules/${encodeURIComponent(delBtn.dataset.deleteId)}`, {
            method: 'DELETE',
          });
          showAlert(`Rule ${res.rule_code} deleted.`);
          await refreshDashboard();
        } catch (err) {
          showAlert(err.message, true);
        }
      }
    });

    document.getElementById('loadSamplePayloadBtn')?.addEventListener('click', () => {
      const trigger = document.getElementById('runnerTriggerEvent').value;
      loadSamplePayloadForEvent(trigger);
    });

    document.getElementById('runnerTriggerEvent')?.addEventListener('change', (evt) => {
      loadSamplePayloadForEvent(evt.target.value);
    });

    document.getElementById('simulateBtn')?.addEventListener('click', () => runEvent('simulate'));
    document.getElementById('eventRunnerForm')?.addEventListener('submit', (evt) => {
      evt.preventDefault();
      runEvent('dispatch');
    });

    document.getElementById('filterTriggerSelect')?.addEventListener('change', refreshDashboard);
    document.getElementById('filterRunStatusSelect')?.addEventListener('change', refreshDashboard);
  }

  function init() {
    resetRuleForm();
    loadSamplePayloadForEvent('BOOKING_CREATED');
    bindEvents();
    refreshDashboard();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
