/**
 * FixConnect Incentives & Monthly Payroll Controller
 * Shared workbench controller for Technician Payslips and Admin Payroll Governance.
 */
(function () {
  'use strict';

  function resolveApiBaseUrl() {
    if (typeof window === 'undefined') return 'http://127.0.0.1:5000/api';
    const origin = window.location.origin;
    if (!origin || origin === 'null' || window.location.protocol === 'file:') {
      return 'http://127.0.0.1:5000/api';
    }
    return `${origin}/api`;
  }

  function escapeHtml(value) {
    return String(value ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function formatInr(value) {
    const num = Number(value || 0);
    return `INR ${num.toFixed(2)}`;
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
    const box = document.getElementById('payrollAlert');
    if (!box) return;
    box.textContent = message;
    box.className = isError ? 'fc-alert fc-alert-error' : 'fc-alert fc-alert-success';
    box.style.display = 'block';
  }

  async function apiFetch(path, options = {}) {
    const resp = await fetch(`${resolveApiBaseUrl()}${path}`, {
      ...options,
      headers: { ...getAuthHeaders(), ...(options.headers || {}) },
    });
    const payload = await resp.json().catch(() => ({}));
    if (!resp.ok || payload.success === false) {
      throw new Error(payload.message || `HTTP ${resp.status}`);
    }
    return payload.data;
  }

  function defaultCurrentMonth() {
    const now = new Date();
    const m = String(now.getMonth() + 1).padStart(2, '0');
    return `${now.getFullYear()}-${m}`;
  }

  // -------------------------------------------------------------------------
  // Technician Payslips Portal
  // -------------------------------------------------------------------------
  async function loadTechnicianPortal() {
    const monthVal = document.getElementById('techMonthFilter')?.value || '';
    const qs = monthVal ? `?pay_month=${encodeURIComponent(monthVal)}` : '';

    const [summary, slipsData, tiersData, adjData] = await Promise.all([
      apiFetch(`/incentives-payroll/summary${qs}`),
      apiFetch(`/incentives-payroll/slips${qs}`),
      apiFetch('/incentives-payroll/tiers'),
      apiFetch(`/incentives-payroll/adjustments${qs}`),
    ]);

    document.getElementById('kpiNetPayable').textContent = formatInr(summary.net_payable_total);
    document.getElementById('kpiIncentiveTotal').textContent = formatInr(summary.incentive_bonus_total);
    document.getElementById('kpiDeductionsTotal').textContent = formatInr(summary.deductions_total);
    document.getElementById('kpiTdsTotal').textContent = formatInr(summary.tds_194c_total);

    renderTechSlips(slipsData.slips || []);
    renderTechTiers(tiersData.tiers || []);
    renderTechAdjustments(adjData.adjustments || []);
  }

  function renderTechSlips(slips) {
    const tbody = document.getElementById('techSlipsBody');
    if (!tbody) return;
    tbody.innerHTML = slips.length
      ? slips
          .map(
            (s) => `
          <tr>
            <td><strong>${escapeHtml(s.slip_number)}</strong></td>
            <td>${escapeHtml(s.pay_month)}</td>
            <td>${escapeHtml(s.completed_jobs)} / ${escapeHtml(s.sla_compliance_pct)}%</td>
            <td><span class="fc-badge">${escapeHtml(s.tier_achieved)}</span></td>
            <td>${escapeHtml(formatInr(s.base_payout))}</td>
            <td>${escapeHtml(formatInr(s.incentive_bonus_total))}</td>
            <td>${escapeHtml(formatInr(s.deductions_total))}</td>
            <td>${escapeHtml(formatInr(s.tds_194c_deducted))}</td>
            <td><strong>${escapeHtml(formatInr(s.net_payable))}</strong></td>
            <td>${escapeHtml(s.status)}${s.utr_reference ? `<br><small>${escapeHtml(s.utr_reference)}</small>` : ''}</td>
            <td><button type="button" class="fc-btn fc-btn-sm" data-inspect-slip="${escapeHtml(s.id)}">Inspect</button></td>
          </tr>`
          )
          .join('')
      : '<tr><td colspan="11">No payout slips issued yet.</td></tr>';
  }

  function renderTechTiers(tiers) {
    const tbody = document.getElementById('techTiersBody');
    if (!tbody) return;
    tbody.innerHTML = tiers.length
      ? tiers
          .map(
            (t) => `
          <tr>
            <td><strong>${escapeHtml(t.tier_code)}</strong></td>
            <td>${escapeHtml(t.min_sla_pct)}%</td>
            <td>${escapeHtml(t.min_jobs_completed)}</td>
            <td>${escapeHtml(formatInr(t.bonus_per_job))}</td>
            <td>${escapeHtml(t.streak_multiplier_pct)}%</td>
          </tr>`
          )
          .join('')
      : '<tr><td colspan="5">No active incentive tiers configured.</td></tr>';
  }

  function renderTechAdjustments(rows) {
    const tbody = document.getElementById('techAdjustmentsBody');
    if (!tbody) return;
    tbody.innerHTML = rows.length
      ? rows
          .map(
            (a) => `
          <tr>
            <td>${escapeHtml(a.entry_ref)}</td>
            <td>${escapeHtml(a.pay_month)}</td>
            <td><span class="fc-badge">${escapeHtml(a.entry_type)}</span></td>
            <td>${a.is_deduction ? '-' : '+'}${escapeHtml(formatInr(a.amount))}</td>
            <td>${escapeHtml(a.description)}</td>
          </tr>`
          )
          .join('')
      : '<tr><td colspan="5">No adjustment entries recorded.</td></tr>';
  }

  async function inspectSlip(slipId) {
    const slip = await apiFetch(`/incentives-payroll/slips/${encodeURIComponent(slipId)}`);
    const panel = document.getElementById('slipDetailPanel');
    if (!panel) return;
    document.getElementById('detailSlipTitle').textContent = `${slip.slip_number} (${slip.pay_month})`;
    document.getElementById('detailSlipSummary').innerHTML = `
      <strong>Tier:</strong> ${escapeHtml(slip.tier_achieved)} |
      <strong>Base:</strong> ${escapeHtml(formatInr(slip.base_payout))} |
      <strong>Incentives:</strong> ${escapeHtml(formatInr(slip.incentive_bonus_total))} |
      <strong>Deductions:</strong> ${escapeHtml(formatInr(slip.deductions_total))} |
      <strong>Gross:</strong> ${escapeHtml(formatInr(slip.gross_payout))} |
      <strong>TDS 194C:</strong> ${escapeHtml(formatInr(slip.tds_194c_deducted))} |
      <strong>Net:</strong> ${escapeHtml(formatInr(slip.net_payable))}
    `;
    const adjs = slip.adjustments || [];
    document.getElementById('detailAdjustmentsBody').innerHTML = adjs.length
      ? adjs
          .map(
            (a) => `
          <tr>
            <td>${escapeHtml(a.entry_ref)}</td>
            <td>${escapeHtml(a.entry_type)}</td>
            <td>${a.is_deduction ? '-' : '+'}${escapeHtml(formatInr(a.amount))}</td>
            <td>${escapeHtml(a.description)}</td>
          </tr>`
          )
          .join('')
      : '<tr><td colspan="4">No manual adjustment entries attached to this month.</td></tr>';
    panel.style.display = 'block';
  }

  function initTechnicianEvents() {
    document.getElementById('btnTechRefresh')?.addEventListener('click', () => {
      loadTechnicianPortal().catch((err) => showAlert(err.message, true));
    });
    document.getElementById('techMonthFilter')?.addEventListener('change', () => {
      loadTechnicianPortal().catch((err) => showAlert(err.message, true));
    });
    document.getElementById('techSlipsBody')?.addEventListener('click', (ev) => {
      const btn = ev.target.closest('[data-inspect-slip]');
      if (!btn) return;
      inspectSlip(btn.getAttribute('data-inspect-slip')).catch((err) => showAlert(err.message, true));
    });
  }

  // -------------------------------------------------------------------------
  // Admin Payroll Workbench
  // -------------------------------------------------------------------------
  function readSlipFormPayload() {
    return {
      technician_id: document.getElementById('slipTechId').value,
      pay_month: document.getElementById('slipPayMonth').value,
      completed_jobs: document.getElementById('slipJobs').value,
      sla_compliance_pct: document.getElementById('slipSlaPct').value,
      base_payout: document.getElementById('slipBasePayout').value,
      consecutive_sla_passes: document.getElementById('slipStreakPasses').value,
      first_time_fix_count: document.getElementById('slipFtfCount').value,
      entity_type: document.getElementById('slipEntityType').value,
    };
  }

  async function loadAdminPortal() {
    const [summary, slipsData, tiersData, adjData] = await Promise.all([
      apiFetch('/incentives-payroll/summary'),
      apiFetch('/incentives-payroll/slips'),
      apiFetch('/incentives-payroll/tiers?all=1'),
      apiFetch('/incentives-payroll/adjustments'),
    ]);

    document.getElementById('adminKpiSlipCount').textContent = String(summary.active_slips ?? 0);
    document.getElementById('adminKpiGross').textContent = formatInr(summary.gross_payout_total);
    document.getElementById('adminKpiTds').textContent = formatInr(summary.tds_194c_total);
    document.getElementById('adminKpiNet').textContent = formatInr(summary.net_payable_total);

    renderAdminSlips(slipsData.slips || []);
    renderAdminTiers(tiersData.tiers || []);
    renderAdminAdjustments(adjData.adjustments || []);
  }

  function renderAdminSlips(slips) {
    const tbody = document.getElementById('adminSlipsBody');
    if (!tbody) return;
    tbody.innerHTML = slips.length
      ? slips
          .map((s) => {
            let actions = '';
            if (s.status === 'DRAFT') {
              actions = `
                <button type="button" class="fc-btn fc-btn-sm" data-slip-action="APPROVED" data-slip-id="${escapeHtml(s.id)}">Approve</button>
                <button type="button" class="fc-btn fc-btn-sm fc-btn-danger" data-slip-action="VOIDED" data-slip-id="${escapeHtml(s.id)}">Void</button>
              `;
            } else if (s.status === 'APPROVED') {
              actions = `
                <button type="button" class="fc-btn fc-btn-sm fc-btn-primary" data-slip-action="PAID" data-slip-id="${escapeHtml(s.id)}">Mark Paid</button>
                <button type="button" class="fc-btn fc-btn-sm fc-btn-danger" data-slip-action="VOIDED" data-slip-id="${escapeHtml(s.id)}">Void</button>
              `;
            } else {
              actions = `<span class="text-muted">${escapeHtml(s.status)}</span>`;
            }

            return `
              <tr>
                <td><strong>${escapeHtml(s.slip_number)}</strong></td>
                <td>#${escapeHtml(s.technician_id)}</td>
                <td>${escapeHtml(s.pay_month)}</td>
                <td><span class="fc-badge">${escapeHtml(s.tier_achieved)}</span></td>
                <td>${escapeHtml(formatInr(s.gross_payout))}</td>
                <td>${escapeHtml(formatInr(s.incentive_bonus_total))}</td>
                <td>${escapeHtml(formatInr(s.deductions_total))}</td>
                <td>${escapeHtml(formatInr(s.tds_194c_deducted))}</td>
                <td><strong>${escapeHtml(formatInr(s.net_payable))}</strong></td>
                <td>${escapeHtml(s.status)}</td>
                <td>${escapeHtml(s.utr_reference || '-')}</td>
                <td>${actions}</td>
              </tr>`;
          })
          .join('')
      : '<tr><td colspan="12">No monthly payout slips generated yet.</td></tr>';
  }

  function renderAdminTiers(tiers) {
    const tbody = document.getElementById('adminTiersBody');
    if (!tbody) return;
    tbody.innerHTML = tiers.length
      ? tiers
          .map(
            (t) => `
          <tr>
            <td><strong>${escapeHtml(t.tier_code)}</strong></td>
            <td>${escapeHtml(t.tier_name)}</td>
            <td>${escapeHtml(t.min_sla_pct)}%</td>
            <td>${escapeHtml(t.min_jobs_completed)}</td>
            <td>${escapeHtml(formatInr(t.bonus_per_job))}</td>
            <td>${escapeHtml(t.streak_multiplier_pct)}%</td>
            <td>${t.active ? 'YES' : 'NO'}</td>
          </tr>`
          )
          .join('')
      : '<tr><td colspan="7">No tiers found. Click Sync Canonical Tiers.</td></tr>';
  }

  function renderAdminAdjustments(rows) {
    const tbody = document.getElementById('adminAdjustmentsBody');
    if (!tbody) return;
    tbody.innerHTML = rows.length
      ? rows
          .map(
            (a) => `
          <tr>
            <td>${escapeHtml(a.entry_ref)}</td>
            <td>#${escapeHtml(a.technician_id)}</td>
            <td>${escapeHtml(a.pay_month)}</td>
            <td>${escapeHtml(a.entry_type)}</td>
            <td>${a.is_deduction ? '-' : '+'}${escapeHtml(formatInr(a.amount))}</td>
            <td>${escapeHtml(a.description)}</td>
          </tr>`
          )
          .join('')
      : '<tr><td colspan="6">No adjustment entries recorded yet.</td></tr>';
  }

  function initAdminEvents() {
    const monthNow = defaultCurrentMonth();
    const adjMonthEl = document.getElementById('adjPayMonth');
    const slipMonthEl = document.getElementById('slipPayMonth');
    if (adjMonthEl && !adjMonthEl.value) adjMonthEl.value = monthNow;
    if (slipMonthEl && !slipMonthEl.value) slipMonthEl.value = monthNow;

    document.getElementById('btnSyncTiers')?.addEventListener('click', async () => {
      try {
        await apiFetch('/incentives-payroll/tiers/sync', { method: 'POST' });
        showAlert('Canonical SILVER, GOLD, and PLATINUM tiers synchronized.');
        await loadAdminPortal();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('btnExportCsv')?.addEventListener('click', async () => {
      try {
        const resp = await fetch(`${resolveApiBaseUrl()}/incentives-payroll/slips.csv`, {
          headers: getAuthHeaders(),
        });
        if (!resp.ok) throw new Error(`Export failed (${resp.status})`);
        const blob = await resp.blob();
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = 'monthly_payout_slips.csv';
        document.body.appendChild(link);
        link.click();
        link.remove();
        URL.revokeObjectURL(url);
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('tierForm')?.addEventListener('submit', async (ev) => {
      ev.preventDefault();
      try {
        const tier = await apiFetch('/incentives-payroll/tiers', {
          method: 'POST',
          body: JSON.stringify({
            tier_code: document.getElementById('tierCode').value,
            tier_name: document.getElementById('tierName').value,
            min_sla_pct: document.getElementById('tierMinSla').value,
            min_jobs_completed: document.getElementById('tierMinJobs').value,
            bonus_per_job: document.getElementById('tierBonusPerJob').value,
            streak_multiplier_pct: document.getElementById('tierStreakMult').value,
            active: true,
          }),
        });
        showAlert(`Saved tier ${tier.tier_code}.`);
        await loadAdminPortal();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('adjustmentForm')?.addEventListener('submit', async (ev) => {
      ev.preventDefault();
      try {
        const adj = await apiFetch('/incentives-payroll/adjustments', {
          method: 'POST',
          body: JSON.stringify({
            technician_id: document.getElementById('adjTechId').value,
            pay_month: document.getElementById('adjPayMonth').value,
            entry_type: document.getElementById('adjType').value,
            amount: document.getElementById('adjAmount').value,
            description: document.getElementById('adjDesc').value,
          }),
        });
        showAlert(`Recorded ${adj.entry_ref} (${adj.entry_type}).`);
        await loadAdminPortal();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('btnPreviewSlip')?.addEventListener('click', async () => {
      try {
        const res = await apiFetch('/incentives-payroll/slips/preview', {
          method: 'POST',
          body: JSON.stringify(readSlipFormPayload()),
        });
        const box = document.getElementById('slipPreviewBox');
        if (box) {
          box.innerHTML = `
            <strong>Preview (${escapeHtml(res.pay_month)}):</strong>
            Tier <strong>${escapeHtml(res.tier_achieved)}</strong> |
            Base ${escapeHtml(formatInr(res.base_payout))} |
            Bonuses ${escapeHtml(formatInr(res.incentive_bonus_total))} |
            Deductions ${escapeHtml(formatInr(res.deductions_total))} |
            Gross ${escapeHtml(formatInr(res.gross_payout))} |
            TDS 194C (${escapeHtml(res.breakdown?.tds_rate_pct)}%) ${escapeHtml(formatInr(res.tds_194c_deducted))} |
            <strong>Net Payable ${escapeHtml(formatInr(res.net_payable))}</strong>
          `;
          box.style.display = 'block';
        }
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('slipGenerateForm')?.addEventListener('submit', async (ev) => {
      ev.preventDefault();
      try {
        const slip = await apiFetch('/incentives-payroll/slips/generate', {
          method: 'POST',
          body: JSON.stringify(readSlipFormPayload()),
        });
        showAlert(`Generated DRAFT slip ${slip.slip_number}.`);
        await loadAdminPortal();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('adminSlipsBody')?.addEventListener('click', async (ev) => {
      const btn = ev.target.closest('[data-slip-action]');
      if (!btn) return;
      const slipId = btn.getAttribute('data-slip-id');
      const nextStatus = btn.getAttribute('data-slip-action');
      let utr = null;
      if (nextStatus === 'PAID') {
        utr = window.prompt('Enter Bank UTR / NEFT / IMPS Reference:', `UTR${Date.now()}`);
        if (!utr) return;
      }
      try {
        const updated = await apiFetch(`/incentives-payroll/slips/${encodeURIComponent(slipId)}/transition`, {
          method: 'POST',
          body: JSON.stringify({ status: nextStatus, utr_reference: utr }),
        });
        showAlert(`Slip ${updated.slip_number} moved to ${updated.status}.`);
        await loadAdminPortal();
      } catch (err) {
        showAlert(err.message, true);
      }
    });
  }

  document.addEventListener('DOMContentLoaded', () => {
    const role = document.body?.dataset?.payrollRole;
    if (role === 'technician') {
      initTechnicianEvents();
      loadTechnicianPortal().catch((err) => showAlert(err.message, true));
    } else if (role === 'admin') {
      initAdminEvents();
      loadAdminPortal().catch((err) => showAlert(err.message, true));
    }
  });
})();
