(function () {
  const token =
    typeof sessionStorage !== 'undefined'
      ? sessionStorage.getItem('fixconnect_access_token') || ''
      : '';

  let selectedTemplateId = null;

  function escapeHtml(value) {
    return String(value ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function showAlert(message, isError = false) {
    const box = document.getElementById('cmtAlert');
    if (!box) return;
    box.textContent = message;
    box.className = isError ? 'cmt-alert cmt-alert-err' : 'cmt-alert cmt-alert-ok';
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

  function statusBadge(status) {
    const norm = String(status || '').toUpperCase();
    if (norm === 'APPROVED' || norm === 'DELIVERED') {
      return `<span class="cmt-badge cmt-badge-approved">${escapeHtml(norm)}</span>`;
    }
    if (norm === 'DRAFT' || norm === 'RENDERED' || norm === 'DISPATCHED') {
      return `<span class="cmt-badge cmt-badge-draft">${escapeHtml(norm)}</span>`;
    }
    return `<span class="cmt-badge cmt-badge-archived">${escapeHtml(norm)}</span>`;
  }

  async function loadOverview() {
    const overview = await apiRequest('/api/comms-templates/analytics/overview');
    document.getElementById('kpiTotalTemplates').textContent = String(overview.total_templates ?? 0);
    document.getElementById('kpiApprovedTemplates').textContent = String(overview.approved_templates ?? 0);
    const totals = overview.totals || {};
    document.getElementById('kpiTotalSent').textContent = String(totals.sent_count ?? 0);
    document.getElementById('kpiDeliveryRate').textContent = `${totals.delivery_rate_pct ?? 0}%`;
    document.getElementById('kpiOverallCtr').textContent = `${totals.ctr_pct ?? 0}%`;
  }

  async function loadTemplates() {
    const channel = document.getElementById('filterChannel')?.value || '';
    const status = document.getElementById('filterStatus')?.value || '';
    const params = new URLSearchParams();
    if (channel) params.set('channel', channel);
    if (status) params.set('status', status);
    const qs = params.toString();
    const data = await apiRequest(`/api/comms-templates${qs ? `?${qs}` : ''}`);
    renderTemplates(data.templates || []);
  }

  function renderTemplates(templates) {
    const tbody = document.getElementById('templatesTableBody');
    if (!tbody) return;
    if (!templates.length) {
      tbody.innerHTML = '<tr><td colspan="5" class="cmt-muted">No templates match current filters.</td></tr>';
      return;
    }
    tbody.innerHTML = templates
      .map(
        (t) => `
      <tr>
        <td>
          <strong>${escapeHtml(t.template_code)}</strong>
          <div class="cmt-muted">${escapeHtml(t.name)} (v${escapeHtml(t.active_version)})</div>
        </td>
        <td>
          ${escapeHtml(t.channel)}
          ${t.dlt_template_id ? `<div class="cmt-muted">DLT: ${escapeHtml(t.dlt_template_id)}</div>` : ''}
        </td>
        <td>${escapeHtml(t.event_trigger)}</td>
        <td>${statusBadge(t.status)}</td>
        <td>
          <button type="button" class="cmt-btn cmt-btn-sm" data-select-id="${escapeHtml(t.id)}">Open</button>
          ${t.status === 'DRAFT' ? `<button type="button" class="cmt-btn cmt-btn-sm cmt-btn-success" data-approve-id="${escapeHtml(t.id)}">Approve</button>` : ''}
        </td>
      </tr>`
      )
      .join('');
  }

  async function selectTemplate(templateId) {
    selectedTemplateId = Number(templateId);
    const [tpl, analytics] = await Promise.all([
      apiRequest(`/api/comms-templates/${selectedTemplateId}`),
      apiRequest(`/api/comms-templates/${selectedTemplateId}/analytics`),
    ]);

    document.getElementById('studioWorkspace').style.display = 'block';
    const actionsBar = document.getElementById('selectedTemplateActions');
    actionsBar.style.display = 'flex';
    document.getElementById('btnApproveSelected').disabled = tpl.status === 'ARCHIVED';
    document.getElementById('btnArchiveSelected').disabled = tpl.status === 'ARCHIVED';

    const reqVars = (tpl.required_vars || []).join(', ') || 'auto';
    document.getElementById('selectedTemplateMeta').textContent =
      `${tpl.template_code} • ${tpl.channel} • ${tpl.event_trigger} • v${tpl.active_version} • Status: ${tpl.status} • Required vars: ${reqVars}`;

    renderVariantsAnalytics(analytics);
  }

  function renderVariantsAnalytics(analytics) {
    const tbody = document.getElementById('variantsTableBody');
    if (!tbody) return;
    const rows = analytics.variants || [];
    const winnerRef = analytics.winning_variant_ref;
    if (!rows.length) {
      tbody.innerHTML = '<tr><td colspan="11" class="cmt-muted">No variants published yet.</td></tr>';
      return;
    }
    tbody.innerHTML = rows
      .map(
        (v) => `
      <tr>
        <td>
          <code>${escapeHtml(v.variant_ref)}</code>
          ${winnerRef && winnerRef === v.variant_ref ? '<span class="cmt-badge cmt-badge-approved">WINNER</span>' : ''}
        </td>
        <td>v${escapeHtml(v.version_num)}</td>
        <td>${escapeHtml(v.language)}</td>
        <td>${escapeHtml(v.variant_label)}</td>
        <td>${escapeHtml(v.traffic_weight_pct)}%</td>
        <td>${escapeHtml(v.sent_count)}</td>
        <td>${escapeHtml(v.delivered_count)}</td>
        <td>${escapeHtml(v.clicked_count)}</td>
        <td>${escapeHtml(v.delivery_rate_pct)}%</td>
        <td><strong>${escapeHtml(v.ctr_pct)}%</strong></td>
        <td>${v.is_active ? 'Yes' : 'No'}</td>
      </tr>`
      )
      .join('');
  }

  async function loadAuditLogs() {
    const data = await apiRequest('/api/comms-templates/audit-logs?limit=25');
    const logs = data.audit_logs || [];
    const tbody = document.getElementById('auditLogsBody');
    if (!tbody) return;
    if (!logs.length) {
      tbody.innerHTML = '<tr><td colspan="6" class="cmt-muted">No render or dispatch audit logs recorded yet.</td></tr>';
      return;
    }
    tbody.innerHTML = logs
      .map(
        (l) => `
      <tr>
        <td><code>${escapeHtml(l.audit_ref)}</code></td>
        <td>${escapeHtml(l.channel)}</td>
        <td>${escapeHtml(l.language)}</td>
        <td><code>${escapeHtml(l.recipient_masked)}</code></td>
        <td>${statusBadge(l.delivery_status)}</td>
        <td>${escapeHtml(l.rendered_preview)}</td>
      </tr>`
      )
      .join('');
  }

  async function refreshAll() {
    try {
      await Promise.all([loadOverview(), loadTemplates(), loadAuditLogs()]);
      if (selectedTemplateId) {
        await selectTemplate(selectedTemplateId);
      }
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  function showRenderOutput(result) {
    const box = document.getElementById('renderOutputBox');
    if (!box) return;
    const parts = [
      `Variant: ${result.selected_variant?.variant_label || '-'} (${result.selected_variant?.variant_ref || ''})`,
      result.rendered_subject ? `Subject: ${result.rendered_subject}` : null,
      `Body: ${result.rendered_body}`,
      result.sms_metrics
        ? `SMS Segments: ${result.sms_metrics.segment_count}/${result.sms_metrics.max_allowed_segments} (${result.sms_metrics.encoding}, ${result.sms_metrics.char_count} chars)`
        : null,
      `Audit: ${result.audit_log?.audit_ref || ''} [${result.audit_log?.delivery_status || ''}]`,
    ].filter(Boolean);
    box.textContent = parts.join('\n');
    box.style.display = 'block';
  }

  function bindEvents() {
    document.getElementById('btnRefreshAll')?.addEventListener('click', refreshAll);
    document.getElementById('filterChannel')?.addEventListener('change', () => loadTemplates().catch((e) => showAlert(e.message, true)));
    document.getElementById('filterStatus')?.addEventListener('change', () => loadTemplates().catch((e) => showAlert(e.message, true)));

    document.getElementById('createTemplateForm')?.addEventListener('submit', async (ev) => {
      ev.preventDefault();
      try {
        const rawVars = document.getElementById('tplRequiredVars').value || '';
        const required_vars = rawVars
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean);
        const created = await apiRequest('/api/comms-templates', {
          method: 'POST',
          body: JSON.stringify({
            template_code: document.getElementById('tplCode').value,
            name: document.getElementById('tplName').value,
            channel: document.getElementById('tplChannel').value,
            event_trigger: document.getElementById('tplEventTrigger').value,
            dlt_template_id: document.getElementById('tplDltId').value || null,
            required_vars,
          }),
        });
        showAlert(`Template ${created.template_code} created in DRAFT.`);
        ev.target.reset();
        selectedTemplateId = created.id;
        await refreshAll();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('templatesTableBody')?.addEventListener('click', async (ev) => {
      const target = ev.target;
      if (!(target instanceof HTMLElement)) return;
      const selectId = target.getAttribute('data-select-id');
      const approveId = target.getAttribute('data-approve-id');
      try {
        if (selectId) {
          await selectTemplate(Number(selectId));
        } else if (approveId) {
          await apiRequest(`/api/comms-templates/${approveId}/approve`, { method: 'POST' });
          showAlert('Template approved.');
          selectedTemplateId = Number(approveId);
          await refreshAll();
        }
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('btnApproveSelected')?.addEventListener('click', async () => {
      if (!selectedTemplateId) return;
      try {
        await apiRequest(`/api/comms-templates/${selectedTemplateId}/approve`, { method: 'POST' });
        showAlert('Template approved for live dispatch.');
        await refreshAll();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('btnArchiveSelected')?.addEventListener('click', async () => {
      if (!selectedTemplateId) return;
      try {
        await apiRequest(`/api/comms-templates/${selectedTemplateId}/archive`, { method: 'POST' });
        showAlert('Template archived.');
        await refreshAll();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('publishVariantForm')?.addEventListener('submit', async (ev) => {
      ev.preventDefault();
      if (!selectedTemplateId) return;
      try {
        const res = await apiRequest(`/api/comms-templates/${selectedTemplateId}/variants`, {
          method: 'POST',
          body: JSON.stringify({
            language: document.getElementById('varLanguage').value,
            variant_label: document.getElementById('varLabel').value,
            traffic_weight_pct: Number(document.getElementById('varWeight').value),
            subject_line: document.getElementById('varSubject').value || null,
            body_text: document.getElementById('varBody').value,
            bump_version: document.getElementById('varBumpVersion').checked,
          }),
        });
        showAlert(`Published ${res.variant.variant_label} v${res.variant.version_num} (${res.variant.variant_ref}).`);
        await refreshAll();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    function parseSimVariables() {
      const raw = document.getElementById('simVarsJson').value || '{}';
      return JSON.parse(raw);
    }

    document.getElementById('btnDryRunPreview')?.addEventListener('click', async () => {
      if (!selectedTemplateId) return;
      try {
        const result = await apiRequest(`/api/comms-templates/${selectedTemplateId}/render-preview`, {
          method: 'POST',
          body: JSON.stringify({
            language: document.getElementById('simLanguage').value,
            recipient: document.getElementById('simRecipient').value,
            dispatch_seed: document.getElementById('simSeed').value,
            variables: parseSimVariables(),
          }),
        });
        showRenderOutput(result);
        showAlert('Dry-run render preview completed.');
        await loadAuditLogs();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('simulateForm')?.addEventListener('submit', async (ev) => {
      ev.preventDefault();
      if (!selectedTemplateId) return;
      try {
        const result = await apiRequest(`/api/comms-templates/${selectedTemplateId}/simulate-dispatch`, {
          method: 'POST',
          body: JSON.stringify({
            language: document.getElementById('simLanguage').value,
            recipient: document.getElementById('simRecipient').value,
            dispatch_seed: document.getElementById('simSeed').value,
            simulate_outcome: document.getElementById('simOutcome').value,
            clicked: document.getElementById('simClicked').checked,
            variables: parseSimVariables(),
          }),
        });
        showRenderOutput(result);
        showAlert(`Simulated dispatch recorded (${result.audit_log.delivery_status}).`);
        await refreshAll();
      } catch (err) {
        showAlert(err.message, true);
      }
    });
  }

  document.addEventListener('DOMContentLoaded', () => {
    bindEvents();
    refreshAll();
  });
})();
