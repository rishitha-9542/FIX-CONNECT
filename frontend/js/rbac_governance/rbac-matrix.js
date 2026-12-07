/**
 * FixConnect Fine-Grained RBAC Matrix & Maker-Checker Governance Console
 */
(function () {
  'use strict';

  function resolveApiBase() {
    if (typeof window === 'undefined') return 'http://127.0.0.1:5000/api/rbac-governance';
    const origin = window.location.origin;
    if (!origin || origin === 'null' || window.location.protocol === 'file:') {
      return 'http://127.0.0.1:5000/api/rbac-governance';
    }
    return `${origin}/api/rbac-governance`;
  }

  function escapeHtml(value) {
    return String(value ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function getAuthHeaders() {
    const token =
      typeof sessionStorage !== 'undefined'
        ? sessionStorage.getItem('fixconnect_access_token')
        : null;
    return {
      'Content-Type': 'application/json',
      Accept: 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showAlert(message, isError = false) {
    const box = document.getElementById('rgAlert');
    if (!box) return;
    box.textContent = message;
    box.className = isError ? 'fc-alert fc-alert-error' : 'fc-alert fc-alert-success';
    box.style.display = 'block';
  }

  async function apiRequest(path, options = {}) {
    const resp = await fetch(`${resolveApiBase()}${path}`, {
      ...options,
      credentials: 'include',
      headers: { ...getAuthHeaders(), ...(options.headers || {}) },
    });
    const body = await resp.json().catch(() => ({}));
    if (!resp.ok || body.success === false) {
      throw new Error(body.message || `Request failed (${resp.status})`);
    }
    return body.data;
  }

  function riskBadgeClass(risk) {
    if (risk === 'CRITICAL') return 'fc-badge fc-badge-danger';
    if (risk === 'HIGH') return 'fc-badge fc-badge-warning';
    if (risk === 'MEDIUM') return 'fc-badge fc-badge-info';
    return 'fc-badge fc-badge-success';
  }

  function decisionBadgeClass(decision) {
    if (decision === 'ALLOWED' || decision === 'EXECUTED' || decision === 'APPROVED') {
      return 'fc-badge fc-badge-success';
    }
    if (decision === 'DENIED' || decision === 'REJECTED' || decision === 'EXPIRED') {
      return 'fc-badge fc-badge-danger';
    }
    return 'fc-badge fc-badge-warning';
  }

  function renderOverview(data) {
    const matrix = data.matrix || {};
    const grants = data.grants || {};
    const mc = data.maker_checker || {};
    const audits = data.audits || {};

    document.getElementById('kpiActiveRules').textContent = String(matrix.active_rules || 0);
    document.getElementById('kpiDualControlRules').textContent =
      `${matrix.dual_control_rules || 0} dual-control`;
    document.getElementById('kpiActiveGrants').textContent = String(grants.active_grants || 0);
    document.getElementById('kpiBreakglassGrants').textContent =
      `${grants.emergency_breakglass_active || 0} emergency breakglass`;
    document.getElementById('kpiPendingMc').textContent = String(mc.pending_queue_count || 0);
    document.getElementById('kpiBreachedMc').textContent = `${mc.sla_breached_count || 0} SLA breached`;
    document.getElementById('kpiDeniedAudits').textContent =
      `${audits.denied_count || 0} / ${audits.critical_events_count || 0}`;
    document.getElementById('kpiChainStatus').textContent = audits.chain_valid
      ? `Chain valid (${audits.total_records || 0} records)`
      : 'CHAIN INTEGRITY ALERT';
  }

  function renderMatrixTable(rules) {
    const tbody = document.getElementById('matrixTableBody');
    if (!tbody) return;
    tbody.innerHTML = rules.length
      ? rules
          .map(
            (r) => `
          <tr>
            <td><code>${escapeHtml(r.rule_ref)}</code></td>
            <td><strong>${escapeHtml(r.role_name)}</strong></td>
            <td><code>${escapeHtml(r.permission_key)}</code></td>
            <td>${escapeHtml(r.resource_scope)}</td>
            <td><span class="${decisionBadgeClass(r.effect === 'ALLOW' ? 'ALLOWED' : 'DENIED')}">${escapeHtml(r.effect)}</span></td>
            <td><span class="${riskBadgeClass(r.risk_tier)}">${escapeHtml(r.risk_tier)}</span></td>
            <td>${r.requires_maker_checker ? `Yes (quorum ${escapeHtml(r.min_checker_quorum)})` : 'No'}</td>
            <td>
              <button type="button" class="fc-btn fc-btn-sm js-delete-rule" data-rule-id="${escapeHtml(r.id)}">Delete</button>
            </td>
          </tr>`
          )
          .join('')
      : '<tr><td colspan="8">No matrix rules configured yet.</td></tr>';
  }

  function renderGrantsTable(grants) {
    const tbody = document.getElementById('grantsTableBody');
    if (!tbody) return;
    tbody.innerHTML = grants.length
      ? grants
          .map(
            (g) => `
          <tr>
            <td><code>${escapeHtml(g.grant_ref)}</code></td>
            <td>#${escapeHtml(g.user_id)} ${g.user_email ? `(${escapeHtml(g.user_email)})` : ''}</td>
            <td><code>${escapeHtml(g.permission_key)}</code></td>
            <td>${escapeHtml(g.resource_scope)}</td>
            <td><span class="${decisionBadgeClass(g.effect === 'ALLOW' ? 'ALLOWED' : 'DENIED')}">${escapeHtml(g.effect)}</span></td>
            <td>${escapeHtml(g.elevation_mode)}</td>
            <td>${escapeHtml(g.expires_at || 'No expiry')}</td>
            <td>${g.revoked ? 'REVOKED' : g.is_active ? 'ACTIVE' : 'INACTIVE'}</td>
            <td>
              ${
                g.revoked
                  ? '-'
                  : `<button type="button" class="fc-btn fc-btn-sm js-revoke-grant" data-grant-id="${escapeHtml(g.id)}">Revoke</button>`
              }
            </td>
          </tr>`
          )
          .join('')
      : '<tr><td colspan="9">No active user scoped grants.</td></tr>';
  }

  function renderMakerCheckerQueue(requests) {
    const tbody = document.getElementById('mcQueueBody');
    if (!tbody) return;
    tbody.innerHTML = requests.length
      ? requests
          .map((req) => {
            const actionable = req.status === 'PENDING' || req.status === 'PARTIALLY_APPROVED';
            const slaTag = req.sla_breached ? ' (SLA BREACHED)' : '';
            return `
            <tr>
              <td><code>${escapeHtml(req.request_ref)}</code></td>
              <td>${escapeHtml(req.action_type)}</td>
              <td><code>${escapeHtml(req.permission_key)}</code><br/><small>${escapeHtml(req.resource_scope)}</small></td>
              <td><span class="${riskBadgeClass(req.risk_tier)}">${escapeHtml(req.risk_tier)}</span></td>
              <td>Maker #${escapeHtml(req.maker_user_id)}${req.target_user_id ? `<br/><small>Target #${escapeHtml(req.target_user_id)}</small>` : ''}</td>
              <td>${escapeHtml(req.approvals_count)} / ${escapeHtml(req.required_quorum)}</td>
              <td><span class="${decisionBadgeClass(req.status)}">${escapeHtml(req.status)}</span>${escapeHtml(slaTag)}</td>
              <td>
                ${
                  actionable
                    ? `<button type="button" class="fc-btn fc-btn-sm fc-btn-primary js-mc-approve" data-mc-id="${escapeHtml(req.id)}">Approve</button>
                       <button type="button" class="fc-btn fc-btn-sm js-mc-reject" data-mc-id="${escapeHtml(req.id)}">Reject</button>`
                    : `<span>${escapeHtml(req.decision_notes || 'Completed')}</span>`
                }
              </td>
            </tr>`;
          })
          .join('')
      : '<tr><td colspan="8">No maker-checker requests in queue.</td></tr>';
  }

  function renderAuditsTable(audits) {
    const tbody = document.getElementById('auditsTableBody');
    if (!tbody) return;
    tbody.innerHTML = audits.length
      ? audits
          .map(
            (a) => `
          <tr>
            <td><code>${escapeHtml(a.audit_ref)}</code></td>
            <td>#${escapeHtml(a.actor_user_id ?? '-')} (${escapeHtml(a.actor_role)})</td>
            <td><code>${escapeHtml(a.permission_key)}</code><br/><small>${escapeHtml(a.resource_scope)}</small></td>
            <td><span class="${decisionBadgeClass(a.decision)}">${escapeHtml(a.decision)}</span></td>
            <td><span class="${riskBadgeClass(a.risk_tier)}">${escapeHtml(a.risk_tier)}</span></td>
            <td><code>${escapeHtml(a.reason_code)}</code></td>
            <td><code>${escapeHtml((a.record_hash || '').slice(0, 12))}...</code></td>
            <td>${escapeHtml(a.created_at || '')}</td>
          </tr>`
          )
          .join('')
      : '<tr><td colspan="8">No sensitive access audits recorded yet.</td></tr>';
  }

  async function refreshAll() {
    try {
      const roleFilter = document.getElementById('filterMatrixRole').value;
      const riskFilter = document.getElementById('filterMatrixRisk').value;
      const mcStatusFilter = document.getElementById('filterMcStatus').value;
      const auditDecisionFilter = document.getElementById('filterAuditDecision').value;

      const matrixParams = new URLSearchParams();
      if (roleFilter) matrixParams.set('role_name', roleFilter);
      if (riskFilter) matrixParams.set('risk_tier', riskFilter);

      const mcParams = new URLSearchParams();
      if (mcStatusFilter) mcParams.set('status', mcStatusFilter);

      const auditParams = new URLSearchParams();
      if (auditDecisionFilter) auditParams.set('decision', auditDecisionFilter);

      const [overview, matrixData, grantsData, mcData, auditData] = await Promise.all([
        apiRequest('/overview'),
        apiRequest(`/matrix?${matrixParams.toString()}`),
        apiRequest('/grants'),
        apiRequest(`/maker-checker/requests?${mcParams.toString()}`),
        apiRequest(`/audits?${auditParams.toString()}`),
      ]);

      renderOverview(overview);
      renderMatrixTable(matrixData.rules || []);
      renderGrantsTable(grantsData.grants || []);
      renderMakerCheckerQueue(mcData.requests || []);
      renderAuditsTable(auditData.audits || []);
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  function buildMatrixRulePayload() {
    const riskVal = document.getElementById('ruleRiskTier').value;
    return {
      role_name: document.getElementById('ruleRoleName').value,
      effect: document.getElementById('ruleEffect').value,
      permission_key: document.getElementById('rulePermissionKey').value.trim(),
      resource_scope: document.getElementById('ruleResourceScope').value.trim() || 'GLOBAL',
      risk_tier: riskVal || null,
      requires_maker_checker: document.getElementById('ruleRequiresMc').checked,
      min_checker_quorum: Number(document.getElementById('ruleQuorum').value || 1),
      description: document.getElementById('ruleDescription').value.trim(),
      upsert: document.getElementById('ruleUpsert').checked,
    };
  }

  async function handleMatrixSubmit(event) {
    event.preventDefault();
    try {
      const payload = buildMatrixRulePayload();
      const res = await apiRequest('/matrix', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      showAlert(`Matrix rule ${res.rule.rule_ref} ${res.action}.`);
      await refreshAll();
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  async function handleDiffPreview() {
    try {
      const proposed = buildMatrixRulePayload();
      const diff = await apiRequest('/matrix/diff', {
        method: 'POST',
        body: JSON.stringify({ proposed_rules: [proposed] }),
      });
      const box = document.getElementById('diffPreviewBox');
      box.style.display = 'block';
      box.innerHTML = `
        <strong>Diff Preview:</strong>
        Added: ${escapeHtml(diff.added_count)},
        Modified: ${escapeHtml(diff.modified_count)},
        Removed: ${escapeHtml(diff.removed_count)},
        Escalations: ${escapeHtml(diff.escalation_count)}
        (${diff.has_privilege_escalation ? 'PRIVILEGE ESCALATION DETECTED' : 'No escalation'})
      `;
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  async function handleEvaluateSubmit(event) {
    event.preventDefault();
    try {
      const payload = {
        user_id: Number(document.getElementById('evalUserId').value),
        permission_key: document.getElementById('evalPermissionKey').value.trim(),
        resource_scope: document.getElementById('evalResourceScope').value.trim() || 'GLOBAL',
        has_approved_maker_checker: document.getElementById('evalApprovedMc').checked,
      };
      const res = await apiRequest('/evaluate', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      const ev = res.evaluation;
      const box = document.getElementById('evalResultBox');
      box.style.display = 'block';
      box.innerHTML = `
        <div><strong>Decision:</strong> <span class="${decisionBadgeClass(ev.decision)}">${escapeHtml(ev.decision)}</span></div>
        <div><strong>Allowed:</strong> ${ev.allowed ? 'YES' : 'NO'} | <strong>Risk:</strong> ${escapeHtml(ev.risk_tier)}</div>
        <div><strong>Reason Code:</strong> <code>${escapeHtml(ev.reason_code)}</code></div>
        <div><strong>Matched Source:</strong> ${escapeHtml(ev.matched_source)} (${escapeHtml(ev.matched_ref || 'none')})</div>
      `;
      await refreshAll();
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  async function handleUserGrantSubmit(event) {
    event.preventDefault();
    try {
      const mode = document.getElementById('grantMode').value;
      const payload = {
        user_id: Number(document.getElementById('grantUserId').value),
        effect: document.getElementById('grantEffect').value,
        permission_key: document.getElementById('grantPermissionKey').value.trim(),
        resource_scope: document.getElementById('grantResourceScope').value.trim() || 'GLOBAL',
        elevation_mode: mode,
        ttl_minutes: mode === 'PERMANENT' ? null : Number(document.getElementById('grantTtlMinutes').value || 60),
        reason: document.getElementById('grantReason').value.trim(),
      };
      const res = await apiRequest('/grants', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      showAlert(`Scoped grant ${res.grant.grant_ref} created.`);
      await refreshAll();
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  async function handleMakerCheckerSubmit(event) {
    event.preventDefault();
    try {
      const targetRaw = document.getElementById('mcTargetUserId').value;
      const payload = {
        action_type: document.getElementById('mcActionType').value,
        target_user_id: targetRaw ? Number(targetRaw) : null,
        permission_key: document.getElementById('mcPermissionKey').value.trim(),
        resource_scope: document.getElementById('mcResourceScope').value.trim() || 'GLOBAL',
        required_quorum: Number(document.getElementById('mcRequiredQuorum').value || 1),
        sla_hours: Number(document.getElementById('mcSlaHours').value || 12),
        justification: document.getElementById('mcJustification').value.trim(),
        payload: targetRaw ? { user_id: Number(targetRaw), ttl_minutes: 120 } : {},
      };
      const res = await apiRequest('/maker-checker/requests', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      showAlert(`Maker-checker request ${res.request.request_ref} queued.`);
      await refreshAll();
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  async function handleTableClick(event) {
    const deleteRuleBtn = event.target.closest('.js-delete-rule');
    if (deleteRuleBtn) {
      try {
        await apiRequest(`/matrix/${deleteRuleBtn.dataset.ruleId}`, { method: 'DELETE' });
        showAlert('Matrix rule deleted.');
        await refreshAll();
      } catch (err) {
        showAlert(err.message, true);
      }
      return;
    }

    const revokeGrantBtn = event.target.closest('.js-revoke-grant');
    if (revokeGrantBtn) {
      try {
        await apiRequest(`/grants/${revokeGrantBtn.dataset.grantId}/revoke`, {
          method: 'POST',
          body: JSON.stringify({ reason: 'Revoked from RBAC Governance Console' }),
        });
        showAlert('Scoped grant revoked.');
        await refreshAll();
      } catch (err) {
        showAlert(err.message, true);
      }
      return;
    }

    const approveBtn = event.target.closest('.js-mc-approve');
    if (approveBtn) {
      try {
        const res = await apiRequest(`/maker-checker/requests/${approveBtn.dataset.mcId}/decide`, {
          method: 'POST',
          body: JSON.stringify({ decision: 'APPROVE', decision_notes: 'Approved via RBAC Governance Console' }),
        });
        showAlert(`Request ${res.request.request_ref} -> ${res.request.status}.`);
        await refreshAll();
      } catch (err) {
        showAlert(err.message, true);
      }
      return;
    }

    const rejectBtn = event.target.closest('.js-mc-reject');
    if (rejectBtn) {
      try {
        const res = await apiRequest(`/maker-checker/requests/${rejectBtn.dataset.mcId}/decide`, {
          method: 'POST',
          body: JSON.stringify({ decision: 'REJECT', decision_notes: 'Rejected by checker admin' }),
        });
        showAlert(`Request ${res.request.request_ref} -> ${res.request.status}.`);
        await refreshAll();
      } catch (err) {
        showAlert(err.message, true);
      }
    }
  }

  async function handleVerifyChain() {
    try {
      const res = await apiRequest('/audits/verify-chain');
      showAlert(
        res.chain_valid
          ? `Audit chain verified (${res.total_records} records intact).`
          : `Audit chain broken at ${res.broken_links.length} link(s)!`,
        !res.chain_valid
      );
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  if (typeof document !== 'undefined') {
    document.addEventListener('DOMContentLoaded', function () {
      document.getElementById('matrixRuleForm').addEventListener('submit', handleMatrixSubmit);
      document.getElementById('previewDiffBtn').addEventListener('click', handleDiffPreview);
      document.getElementById('evaluateForm').addEventListener('submit', handleEvaluateSubmit);
      document.getElementById('userGrantForm').addEventListener('submit', handleUserGrantSubmit);
      document.getElementById('makerCheckerForm').addEventListener('submit', handleMakerCheckerSubmit);
      document.getElementById('refreshGovernanceBtn').addEventListener('click', refreshAll);
      document.getElementById('verifyChainBtn').addEventListener('click', handleVerifyChain);

      document.getElementById('filterMatrixRole').addEventListener('change', refreshAll);
      document.getElementById('filterMatrixRisk').addEventListener('change', refreshAll);
      document.getElementById('filterMcStatus').addEventListener('change', refreshAll);
      document.getElementById('filterAuditDecision').addEventListener('change', refreshAll);
      document.addEventListener('click', handleTableClick);

      refreshAll();
    });
  }
})();
