/**
 * FixConnect Warranty Claims Hub, Free Revisit Dispatch & Reserve Arbitration Controller
 */
(function () {
  'use strict';

  function resolveApiBase() {
    if (typeof window === 'undefined') return 'http://127.0.0.1:5000/api/warranty-hub';
    const origin = window.location.origin;
    if (!origin || origin === 'null' || window.location.protocol === 'file:') {
      return 'http://127.0.0.1:5000/api/warranty-hub';
    }
    return `${origin}/api/warranty-hub`;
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
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(Number(value || 0));
  }

  function getAuthHeaders(isJson = true) {
    const token =
      typeof sessionStorage !== 'undefined'
        ? sessionStorage.getItem('fixconnect_access_token')
        : null;
    return {
      ...(isJson ? { 'Content-Type': 'application/json' } : {}),
      Accept: 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showAlert(message, isError = false) {
    const box = document.getElementById('wcAlert');
    if (!box) return;
    box.textContent = message;
    box.className = isError ? 'fc-alert fc-alert-error' : 'fc-alert fc-alert-success';
    box.style.display = 'block';
  }

  async function apiRequest(path, options = {}) {
    const resp = await fetch(`${resolveApiBase()}${path}`, {
      ...options,
      headers: { ...getAuthHeaders(true), ...(options.headers || {}) },
    });
    const body = await resp.json().catch(() => ({}));
    if (!resp.ok || body.success === false) {
      throw new Error(body.message || `Request failed (${resp.status})`);
    }
    return body.data;
  }

  function currentMonthStr() {
    const now = new Date();
    return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`;
  }

  function badgeClassForStatus(status) {
    if (status === 'SOLVENT' || status === 'COMPLETED' || status === 'WAIVED' || status === 'RESOLVED') {
      return 'fc-badge fc-badge-success';
    }
    if (status === 'UNDERFUNDED' || status === 'CRITICAL' || status === 'APPEALED') {
      return 'fc-badge fc-badge-danger';
    }
    return 'fc-badge fc-badge-warning';
  }

  function renderOverview(overview) {
    const res = overview.reserve_summary || {};
    const rev = overview.revisit_summary || {};
    const cls = overview.cluster_summary || {};
    const cb = overview.chargeback_summary || {};

    document.getElementById('kpiReserveBalance').textContent = formatInr(res.net_free_balance_inr || 0);
    document.getElementById('kpiSolvencyRatio').textContent = `Solvency Ratio: ${Number(
      res.overall_solvency_ratio || 0
    ).toFixed(2)}x`;
    document.getElementById('kpiTotalRevisits').textContent = String(rev.total_revisits || 0);
    document.getElementById('kpiActiveRevisits').textContent = `${rev.active_revisits || 0} active / ${
      rev.completed_revisits || 0
    } completed`;
    document.getElementById('kpiOpenClusters').textContent = String(cls.open_clusters || 0);
    document.getElementById('kpiCriticalClusters').textContent = `${cls.critical_or_high_clusters || 0} high/critical severity`;
    document.getElementById('kpiPendingAppeals').textContent = String(cb.pending_appeals || 0);
    document.getElementById('kpiAssessedTotal').textContent = `Total Assessed: ${formatInr(
      cb.total_assessed_inr || 0
    )}`;
  }

  function renderReservePools(pools) {
    const tbody = document.getElementById('reservePoolsBody');
    if (!tbody) return;
    tbody.innerHTML = pools.length
      ? pools
          .map(
            (p) => `
          <tr>
            <td><code>${escapeHtml(p.pool_code)}</code></td>
            <td>${escapeHtml(p.period_month)}<br /><small>${escapeHtml(p.appliance_category)}</small></td>
            <td>${escapeHtml(formatInr(p.current_balance_inr))}</td>
            <td>${escapeHtml(formatInr(p.committed_liability_inr))}</td>
            <td><strong>${escapeHtml(formatInr(p.net_free_balance_inr))}</strong></td>
            <td>${escapeHtml(formatInr(p.minimum_solvency_floor_inr))} (${escapeHtml(
              Number(p.solvency_ratio).toFixed(2)
            )}x)</td>
            <td><span class="${badgeClassForStatus(p.solvency_status)}">${escapeHtml(p.solvency_status)}</span></td>
            <td>
              <button type="button" class="fc-btn fc-btn-sm" data-pool-topup="${escapeHtml(p.id)}">+INR 5,000</button>
              <button type="button" class="fc-btn fc-btn-sm" data-pool-drawdown="${escapeHtml(p.id)}">-INR 1,000</button>
            </td>
          </tr>`
          )
          .join('')
      : '<tr><td colspan="8">No warranty reserve pools configured yet.</td></tr>';
  }

  function renderRevisits(revisits) {
    const tbody = document.getElementById('revisitsBody');
    if (!tbody) return;
    tbody.innerHTML = revisits.length
      ? revisits
          .map(
            (r) => `
          <tr>
            <td><code>${escapeHtml(r.dispatch_code)}</code></td>
            <td>${escapeHtml(r.original_booking_id)}<br /><small>${escapeHtml(r.appliance_category)}</small></td>
            <td>${escapeHtml(r.days_since_repair)}d / 30d</td>
            <td><strong>${escapeHtml(formatInr(r.inspection_fee_inr))}</strong></td>
            <td>${escapeHtml(r.fault_party)}<br /><small>${escapeHtml(r.tech_liability_pct)}% / ${escapeHtml(
              r.oem_liability_pct
            )}% / ${escapeHtml(r.reserve_liability_pct)}%</small></td>
            <td>${escapeHtml(formatInr(r.estimated_revisit_cost_inr))}</td>
            <td><span class="${badgeClassForStatus(r.dispatch_status)}">${escapeHtml(r.dispatch_status)}</span></td>
            <td>
              ${
                r.dispatch_status === 'SCHEDULED'
                  ? `<button type="button" class="fc-btn fc-btn-sm" data-revisit-next="${escapeHtml(
                      r.id
                    )}" data-next-status="IN_PROGRESS">Start</button>`
                  : ''
              }
              ${
                r.dispatch_status !== 'COMPLETED' && r.dispatch_status !== 'CANCELLED'
                  ? `<button type="button" class="fc-btn fc-btn-sm" data-revisit-next="${escapeHtml(
                      r.id
                    )}" data-next-status="COMPLETED">Complete</button>`
                  : ''
              }
            </td>
          </tr>`
          )
          .join('')
      : '<tr><td colspan="8">No free revisit dispatches recorded yet.</td></tr>';
  }

  function renderClusters(clusters) {
    const tbody = document.getElementById('clustersBody');
    if (!tbody) return;
    tbody.innerHTML = clusters.length
      ? clusters
          .map(
            (c) => `
          <tr>
            <td><code>${escapeHtml(c.cluster_code)}</code></td>
            <td><strong>${escapeHtml(c.appliance_category)}</strong><br /><small>${escapeHtml(
              c.root_cause_label
            )}</small></td>
            <td>${escapeHtml(c.claim_count)}</td>
            <td><span class="${badgeClassForStatus(c.severity_tier)}">${escapeHtml(c.severity_tier)}</span></td>
            <td>${escapeHtml(c.status)}</td>
            <td>
              ${
                c.status === 'OPEN'
                  ? `<button type="button" class="fc-btn fc-btn-sm" data-cluster-next="${escapeHtml(
                      c.id
                    )}" data-cluster-status="CAPA_TRIGGERED">Trigger CAPA</button>`
                  : ''
              }
              ${
                c.status !== 'RESOLVED'
                  ? `<button type="button" class="fc-btn fc-btn-sm" data-cluster-next="${escapeHtml(
                      c.id
                    )}" data-cluster-status="RESOLVED">Resolve</button>`
                  : ''
              }
            </td>
          </tr>`
          )
          .join('')
      : '<tr><td colspan="6">No repeat-defect clusters logged yet.</td></tr>';
  }

  function renderChargebacks(chargebacks) {
    const tbody = document.getElementById('chargebacksBody');
    if (!tbody) return;
    tbody.innerHTML = chargebacks.length
      ? chargebacks
          .map((cb) => {
            const effective =
              cb.adjudicated_amount_inr !== null && cb.adjudicated_amount_inr !== undefined
                ? cb.adjudicated_amount_inr
                : cb.chargeback_amount_inr;
            return `
          <tr>
            <td><code>${escapeHtml(cb.chargeback_code)}</code><br /><small>Tech #${escapeHtml(
              cb.technician_id
            )}</small></td>
            <td>${escapeHtml(formatInr(cb.chargeback_amount_inr))} (${escapeHtml(cb.liability_ratio_pct)}%)</td>
            <td><strong>${escapeHtml(formatInr(effective))}</strong></td>
            <td><span class="${badgeClassForStatus(cb.status)}">${escapeHtml(cb.status)}</span>${
              cb.appeal_reason ? `<br /><small>${escapeHtml(cb.appeal_reason)}</small>` : ''
            }</td>
            <td>
              ${
                cb.status === 'ASSESSED' || cb.status === 'APPEALED'
                  ? `<button type="button" class="fc-btn fc-btn-sm" data-cb-adj="${escapeHtml(
                      cb.id
                    )}" data-decision="UPHELD">Uphold</button>
                     <button type="button" class="fc-btn fc-btn-sm" data-cb-adj="${escapeHtml(
                       cb.id
                     )}" data-decision="WAIVED">Waive</button>`
                  : ''
              }
              ${
                cb.status === 'UPHELD' || cb.status === 'PARTIAL_ADJUSTED'
                  ? `<button type="button" class="fc-btn fc-btn-sm" data-cb-adj="${escapeHtml(
                      cb.id
                    )}" data-decision="SETTLED">Settle</button>`
                  : ''
              }
            </td>
          </tr>`;
          })
          .join('')
      : '<tr><td colspan="5">No technician rework chargebacks assessed yet.</td></tr>';
  }

  async function refreshHub() {
    try {
      const month = document.getElementById('globalPeriodFilter')?.value || '';
      const qs = month ? `?period_month=${encodeURIComponent(month)}` : '';
      const [overview, poolsRes, revisitsRes, clustersRes, cbRes] = await Promise.all([
        apiRequest(`/analytics/overview${qs}`),
        apiRequest(`/reserve-pools${qs}`),
        apiRequest('/revisits'),
        apiRequest('/clusters'),
        apiRequest('/chargebacks'),
      ]);
      renderOverview(overview);
      renderReservePools(poolsRes.pools || []);
      renderRevisits(revisitsRes.revisits || []);
      renderClusters(clustersRes.clusters || []);
      renderChargebacks(cbRes.chargebacks || []);
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  async function downloadCsv() {
    try {
      const resp = await fetch(`${resolveApiBase()}/analytics/export.csv`, {
        headers: getAuthHeaders(false),
      });
      if (!resp.ok) throw new Error(`Export failed (${resp.status})`);
      const blob = await resp.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'warranty_claims_arbitration.csv';
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  function wireEvents() {
    document.getElementById('reservePoolForm')?.addEventListener('submit', async (evt) => {
      evt.preventDefault();
      try {
        const payload = {
          period_month: document.getElementById('poolMonth').value,
          appliance_category: document.getElementById('poolCategory').value,
          opening_balance_inr: Number(document.getElementById('poolOpeningBalance').value),
          minimum_solvency_floor_inr: Number(document.getElementById('poolSolvencyFloor').value),
          note: document.getElementById('poolNote').value,
          upsert: Boolean(document.getElementById('poolUpsert').checked),
        };
        const res = await apiRequest('/reserve-pools', {
          method: 'POST',
          body: JSON.stringify(payload),
        });
        showAlert(`Reserve pool ${res.pool.pool_code} ${res.action} (${res.pool.solvency_status}).`);
        await refreshHub();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('revisitForm')?.addEventListener('submit', async (evt) => {
      evt.preventDefault();
      try {
        const payload = {
          original_booking_id: document.getElementById('revBookingId').value,
          appliance_category: document.getElementById('revCategory').value,
          customer_id: Number(document.getElementById('revCustomerId').value),
          original_technician_id: Number(document.getElementById('revTechId').value),
          repair_completed_at: document.getElementById('revCompletedAt').value,
          scheduled_date: document.getElementById('revScheduledDate').value,
          fault_party: document.getElementById('revFaultParty').value,
          estimated_revisit_cost_inr: Number(document.getElementById('revEstCost').value),
          symptom: document.getElementById('revSymptom').value,
          inspection_fee_inr: 0,
          labor_fee_inr: 0,
        };
        const res = await apiRequest('/revisits', {
          method: 'POST',
          body: JSON.stringify(payload),
        });
        showAlert(
          `Free revisit ${res.dispatch.dispatch_code} scheduled at INR 0.00 (Tech chargeback: ${formatInr(
            res.arbitration.tech_chargeback_inr
          )}).`
        );
        await refreshHub();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('reservePoolsBody')?.addEventListener('click', async (evt) => {
      const topBtn = evt.target.closest('[data-pool-topup]');
      const drawBtn = evt.target.closest('[data-pool-drawdown]');
      try {
        if (topBtn) {
          const id = topBtn.getAttribute('data-pool-topup');
          const res = await apiRequest(`/reserve-pools/${id}/top-up`, {
            method: 'POST',
            body: JSON.stringify({ amount_inr: 5000, note: 'Dashboard reserve top-up' }),
          });
          showAlert(`Topped up ${res.pool.pool_code} to ${formatInr(res.pool.current_balance_inr)}.`);
          await refreshHub();
        } else if (drawBtn) {
          const id = drawBtn.getAttribute('data-pool-drawdown');
          const res = await apiRequest(`/reserve-pools/${id}/drawdown`, {
            method: 'POST',
            body: JSON.stringify({ amount_inr: 1000, note: 'Dashboard reserve drawdown' }),
          });
          showAlert(`Drawn down ${res.pool.pool_code} to ${formatInr(res.pool.current_balance_inr)}.`);
          await refreshHub();
        }
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('revisitsBody')?.addEventListener('click', async (evt) => {
      const btn = evt.target.closest('[data-revisit-next]');
      if (!btn) return;
      try {
        const id = btn.getAttribute('data-revisit-next');
        const nextStatus = btn.getAttribute('data-next-status');
        const res = await apiRequest(`/revisits/${id}/transition`, {
          method: 'POST',
          body: JSON.stringify({ dispatch_status: nextStatus }),
        });
        showAlert(`Dispatch ${res.dispatch.dispatch_code} moved to ${res.dispatch.dispatch_status}.`);
        await refreshHub();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('clustersBody')?.addEventListener('click', async (evt) => {
      const btn = evt.target.closest('[data-cluster-next]');
      if (!btn) return;
      try {
        const id = btn.getAttribute('data-cluster-next');
        const status = btn.getAttribute('data-cluster-status');
        const res = await apiRequest(`/clusters/${id}/transition`, {
          method: 'POST',
          body: JSON.stringify({ status }),
        });
        showAlert(`Cluster ${res.cluster.cluster_code} updated to ${res.cluster.status}.`);
        await refreshHub();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('chargebacksBody')?.addEventListener('click', async (evt) => {
      const btn = evt.target.closest('[data-cb-adj]');
      if (!btn) return;
      try {
        const id = btn.getAttribute('data-cb-adj');
        const decision = btn.getAttribute('data-decision');
        const res = await apiRequest(`/chargebacks/${id}/adjudicate`, {
          method: 'POST',
          body: JSON.stringify({ decision, adjudication_notes: `Admin ${decision} from arbitration desk` }),
        });
        showAlert(`Chargeback ${res.chargeback.chargeback_code} adjudicated as ${res.chargeback.status}.`);
        await refreshHub();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('refreshHubBtn')?.addEventListener('click', refreshHub);
    document.getElementById('globalPeriodFilter')?.addEventListener('change', refreshHub);
    document.getElementById('exportCsvBtn')?.addEventListener('click', downloadCsv);
  }

  document.addEventListener('DOMContentLoaded', () => {
    const defMonth = currentMonthStr();
    const poolMonth = document.getElementById('poolMonth');
    if (poolMonth && !poolMonth.value) poolMonth.value = defMonth;
    const revDate = document.getElementById('revScheduledDate');
    if (revDate && !revDate.value) revDate.value = new Date().toISOString().slice(0, 10);
    wireEvents();
    refreshHub();
  });
})();
