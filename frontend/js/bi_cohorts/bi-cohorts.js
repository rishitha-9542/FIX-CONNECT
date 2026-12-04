/**
 * FixConnect BI Cohort Retention, Margin Waterfalls & Technician Unit Economics Controller
 */
(function () {
  'use strict';

  function resolveApiBase() {
    if (typeof window === 'undefined') return 'http://127.0.0.1:5000/api/bi-cohorts';
    const origin = window.location.origin;
    if (!origin || origin === 'null' || window.location.protocol === 'file:') {
      return 'http://127.0.0.1:5000/api/bi-cohorts';
    }
    return `${origin}/api/bi-cohorts`;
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
    const box = document.getElementById('biAlert');
    if (!box) return;
    box.textContent = message;
    box.className = isError ? 'fc-alert fc-alert-error' : 'fc-alert fc-alert-success';
    box.style.display = 'block';
  }

  async function apiRequest(path, options = {}) {
    const resp = await fetch(`${resolveApiBase()}${path}`, {
      ...options,
      headers: { ...getAuthHeaders(), ...(options.headers || {}) },
    });
    const body = await resp.json().catch(() => ({}));
    if (!resp.ok || body.success === false) {
      throw new Error(body.message || `Request failed (${resp.status})`);
    }
    return body.data;
  }

  function currentMonthStr() {
    const now = new Date();
    const m = String(now.getMonth() + 1).padStart(2, '0');
    return `${now.getFullYear()}-${m}`;
  }

  function gradeBadgeClass(grade) {
    if (grade === 'SCALE_READY') return 'fc-badge fc-badge-success';
    if (grade === 'HEALTHY') return 'fc-badge fc-badge-info';
    return 'fc-badge fc-badge-warning';
  }

  function renderOverview(overview) {
    const cohorts = overview.cohorts || {};
    const grades = cohorts.grade_counts || {};
    const wf = overview.waterfalls || {};
    const tech = overview.tech_economics || {};

    document.getElementById('kpiAvgLtvCac').textContent = `${Number(cohorts.avg_ltv_cac_ratio || 0).toFixed(2)}x`;
    document.getElementById('kpiCohortGrade').textContent = cohorts.overall_health_grade || 'SUBOPTIMAL';
    document.getElementById('kpiScaleHealthy').textContent =
      `${grades.SCALE_READY || 0} / ${grades.HEALTHY || 0}`;
    document.getElementById('kpiTotalSnapshots').textContent = `${cohorts.snapshot_count || 0} snapshots`;
    document.getElementById('kpiPortfolioMarginPct').textContent =
      `${Number(wf.contribution_margin_pct || 0).toFixed(2)}%`;
    document.getElementById('kpiPortfolioMarginInr').textContent = formatInr(wf.contribution_margin_inr || 0);
    document.getElementById('kpiAvgPayback').textContent = `${Number(tech.avg_payback_months || 0).toFixed(2)} mo`;
    document.getElementById('kpiAvgMarginJob').textContent =
      `Avg ${formatInr(tech.avg_net_margin_per_job_inr || 0)} / job`;
  }

  function renderChannelLeaderboard(channels) {
    const tbody = document.getElementById('channelLeaderboardBody');
    if (!tbody) return;
    tbody.innerHTML = channels.length
      ? channels
          .map(
            (c) => `
          <tr>
            <td><strong>${escapeHtml(c.acquisition_channel)}</strong></td>
            <td>${escapeHtml(c.latest_retained_customers)} / ${escapeHtml(c.initial_customers)}</td>
            <td>${escapeHtml(Number(c.weighted_retention_pct).toFixed(2))}%</td>
            <td>${escapeHtml(formatInr(c.blended_ltv_inr))}</td>
            <td>${escapeHtml(formatInr(c.blended_cac_inr))}</td>
            <td><strong>${escapeHtml(Number(c.ltv_cac_ratio).toFixed(2))}x</strong></td>
            <td><span class="${gradeBadgeClass(c.health_grade)}">${escapeHtml(c.health_grade)}</span></td>
          </tr>`
          )
          .join('')
      : '<tr><td colspan="7">No cohort channel records yet.</td></tr>';
  }

  function renderSnapshots(snapshots) {
    const tbody = document.getElementById('snapshotsBody');
    if (!tbody) return;
    tbody.innerHTML = snapshots.length
      ? snapshots
          .map(
            (s) => `
          <tr>
            <td><code>${escapeHtml(s.snapshot_ref)}</code></td>
            <td>${escapeHtml(s.cohort_month)}<br /><small>${escapeHtml(s.acquisition_channel)}</small></td>
            <td>M${escapeHtml(s.month_offset)}</td>
            <td>${escapeHtml(s.retained_customers)}/${escapeHtml(s.initial_customers)} (${escapeHtml(Number(s.retention_rate_pct).toFixed(1))}%)</td>
            <td>${escapeHtml(formatInr(s.computed_ltv_inr))} / ${escapeHtml(formatInr(s.computed_cac_inr))} (<strong>${escapeHtml(Number(s.ltv_cac_ratio).toFixed(2))}x</strong>)</td>
            <td><span class="${gradeBadgeClass(s.health_grade)}">${escapeHtml(s.health_grade)}</span></td>
            <td>
              <button type="button" class="fc-btn fc-btn-sm" data-delete-snapshot="${escapeHtml(s.id)}">Delete</button>
            </td>
          </tr>`
          )
          .join('')
      : '<tr><td colspan="7">No cohort snapshots recorded yet.</td></tr>';
  }

  function renderRetentionCurve(curveRes) {
    const tbody = document.getElementById('retentionCurveBody');
    const banner = document.getElementById('curveSummaryBanner');
    if (!tbody) return;

    let rows = [];
    if (curveRes.curve && Array.isArray(curveRes.curve.points)) {
      rows = curveRes.curve.points;
      if (banner) {
        const pb = curveRes.curve.payback_reached
          ? `CAC payback reached at M${curveRes.curve.payback_offset_month}`
          : 'CAC payback not yet reached';
        banner.textContent = `${curveRes.cohort_month} (${curveRes.acquisition_channel}): Latest retention ${curveRes.curve.latest_retention_rate_pct}% | ${pb}`;
      }
    } else if (curveRes.channels) {
      Object.values(curveRes.channels).forEach((chCurve) => {
        (chCurve.points || []).forEach((pt) => rows.push(pt));
      });
      if (banner) {
        banner.textContent = `${curveRes.cohort_month}: ${curveRes.channel_count || 0} acquisition channel(s) plotted.`;
      }
    }

    tbody.innerHTML = rows.length
      ? rows
          .map(
            (pt) => `
          <tr>
            <td>${escapeHtml(pt.acquisition_channel)}</td>
            <td>M${escapeHtml(pt.month_offset)}</td>
            <td>${escapeHtml(pt.retained_customers)} / ${escapeHtml(pt.initial_customers)}</td>
            <td>${escapeHtml(Number(pt.retention_rate_pct).toFixed(2))}% <small>(${pt.retention_delta_pct >= 0 ? '+' : ''}${escapeHtml(pt.retention_delta_pct)}%)</small></td>
            <td>${escapeHtml(formatInr(pt.computed_ltv_inr))}</td>
            <td><strong>${escapeHtml(Number(pt.ltv_cac_ratio).toFixed(2))}x</strong></td>
            <td>${pt.cac_payback_achieved ? '<span class="fc-badge fc-badge-success">PAID BACK</span>' : '<span class="fc-badge">PENDING</span>'}</td>
          </tr>`
          )
          .join('')
      : '<tr><td colspan="7">No retention curve points for selected cohort month.</td></tr>';
  }

  function renderWaterfallSteps(steps, titleText) {
    const titleEl = document.getElementById('waterfallStepsTitle');
    if (titleEl && titleText) titleEl.textContent = titleText;
    const tbody = document.getElementById('waterfallStepsBody');
    if (!tbody) return;
    tbody.innerHTML = (steps || []).length
      ? steps
          .map(
            (st) => `
          <tr>
            <td><strong>${escapeHtml(st.label)}</strong></td>
            <td>${escapeHtml(formatInr(st.amount_inr))}</td>
            <td>${escapeHtml(formatInr(st.running_balance_inr))}</td>
            <td>${escapeHtml(Number(st.pct_of_net).toFixed(2))}%</td>
          </tr>`
          )
          .join('')
      : '<tr><td colspan="4">No waterfall steps available.</td></tr>';
  }

  function renderWaterfalls(waterfalls) {
    const tbody = document.getElementById('waterfallsBody');
    if (!tbody) return;
    tbody.innerHTML = waterfalls.length
      ? waterfalls
          .map((w) => {
            const reservesPg = Number(w.warranty_reserve_inr || 0) + Number(w.gateway_fees_inr || 0);
            return `
            <tr>
              <td><code>${escapeHtml(w.waterfall_ref)}</code></td>
              <td>${escapeHtml(w.period_month)}<br /><small>${escapeHtml(w.appliance_category)}</small></td>
              <td>${escapeHtml(formatInr(w.gross_billed_inr))}</td>
              <td>${escapeHtml(formatInr(w.net_revenue_inr))}</td>
              <td>${escapeHtml(formatInr(w.parts_cogs_inr))}</td>
              <td>${escapeHtml(formatInr(w.tech_payout_inr))}</td>
              <td>${escapeHtml(formatInr(reservesPg))}</td>
              <td><strong>${escapeHtml(formatInr(w.contribution_margin_inr))}</strong> (${escapeHtml(Number(w.contribution_margin_pct).toFixed(2))}%)</td>
              <td><button type="button" class="fc-btn fc-btn-sm" data-inspect-wf="${escapeHtml(w.id)}">Steps</button></td>
            </tr>`;
          })
          .join('')
      : '<tr><td colspan="9">No category waterfalls recorded yet.</td></tr>';
  }

  function renderTechEconomics(records) {
    const tbody = document.getElementById('techEconBody');
    if (!tbody) return;
    tbody.innerHTML = records.length
      ? records
          .map(
            (r) => `
          <tr>
            <td><code>${escapeHtml(r.econ_ref)}</code><br /><small>${escapeHtml(r.technician_name)} (#${escapeHtml(r.technician_id)})</small></td>
            <td>${escapeHtml(r.period_month)}</td>
            <td>${escapeHtml(r.jobs_completed)}</td>
            <td>${escapeHtml(formatInr(r.gross_revenue_inr))}<br /><small>Pay ${escapeHtml(formatInr(r.incentive_payout_inr))} / Rew ${escapeHtml(formatInr(r.rework_cost_inr))}</small></td>
            <td><strong>${escapeHtml(formatInr(r.net_margin_per_job_inr))}</strong></td>
            <td>${escapeHtml(formatInr(r.onboarding_cac_inr))}</td>
            <td><strong>${escapeHtml(Number(r.payback_months).toFixed(2))} mo</strong><br /><small>${escapeHtml(r.payback_status || '')}</small></td>
          </tr>`
          )
          .join('')
      : '<tr><td colspan="7">No technician unit economics computed yet.</td></tr>';
  }

  async function refreshDashboard() {
    const monthFilter = document.getElementById('globalMonthFilter')?.value || '';
    const qsOverview = monthFilter ? `?period_month=${encodeURIComponent(monthFilter)}` : '';
    const qsCohort = monthFilter ? `?cohort_month=${encodeURIComponent(monthFilter)}` : '';

    try {
      const [overview, snapshotsData, channelsData, waterfallsData, techData] = await Promise.all([
        apiRequest(`/overview${qsOverview}`),
        apiRequest(`/cohorts/snapshots${qsCohort}`),
        apiRequest(`/cohorts/channels${qsCohort}`),
        apiRequest(`/waterfalls${qsOverview}`),
        apiRequest(`/tech-economics${qsOverview}`),
      ]);

      renderOverview(overview);
      renderSnapshots(snapshotsData.snapshots || []);
      renderChannelLeaderboard(channelsData.channels || []);
      renderWaterfalls(waterfallsData.waterfalls || []);
      renderWaterfallSteps(
        waterfallsData.portfolio_summary?.steps || [],
        monthFilter ? `Portfolio Waterfall (${monthFilter})` : 'Portfolio Margin Waterfall Breakdown'
      );
      renderTechEconomics(techData.records || []);

      const curveMonth = document.getElementById('curveMonthInput')?.value || monthFilter;
      if (curveMonth) {
        const curveChannel = document.getElementById('curveChannelSelect')?.value || '';
        const curveQs = `?cohort_month=${encodeURIComponent(curveMonth)}${
          curveChannel ? `&acquisition_channel=${encodeURIComponent(curveChannel)}` : ''
        }`;
        const curveRes = await apiRequest(`/cohorts/retention-curve${curveQs}`);
        renderRetentionCurve(curveRes);
      }
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  async function downloadCsv(dataset) {
    const monthFilter = document.getElementById('globalMonthFilter')?.value || '';
    const qs = `?dataset=${encodeURIComponent(dataset)}${
      monthFilter ? `&month=${encodeURIComponent(monthFilter)}` : ''
    }`;
    try {
      const resp = await fetch(`${resolveApiBase()}/export${qs}`, {
        headers: getAuthHeaders(),
      });
      if (!resp.ok) {
        const errBody = await resp.json().catch(() => ({}));
        throw new Error(errBody.message || `Export failed (${resp.status})`);
      }
      const csvText = await resp.text();
      const blob = new Blob([csvText], { type: 'text/csv;charset=utf-8;' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = dataset === 'waterfalls' ? 'bi_margin_waterfalls.csv' : 'bi_customer_cohorts.csv';
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  function wireEvents() {
    document.getElementById('cohortForm')?.addEventListener('submit', async (evt) => {
      evt.preventDefault();
      try {
        const payload = {
          cohort_month: document.getElementById('cohortMonth').value,
          acquisition_channel: document.getElementById('cohortChannel').value,
          initial_customers: Number(document.getElementById('initialCustomers').value),
          month_offset: Number(document.getElementById('monthOffset').value),
          retained_customers: Number(document.getElementById('retainedCustomers').value),
          cumulative_revenue_inr: Number(document.getElementById('cumulativeRevenue').value),
          acquisition_spend_inr: Number(document.getElementById('acquisitionSpend').value),
          upsert: Boolean(document.getElementById('cohortUpsert').checked),
        };
        const res = await apiRequest('/cohorts/snapshots', {
          method: 'POST',
          body: JSON.stringify(payload),
        });
        showAlert(
          `Snapshot ${res.snapshot.snapshot_ref} ${res.action}: LTV/CAC ${res.snapshot.ltv_cac_ratio}x (${res.snapshot.health_grade}).`
        );
        document.getElementById('curveMonthInput').value = payload.cohort_month;
        await refreshDashboard();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('waterfallForm')?.addEventListener('submit', async (evt) => {
      evt.preventDefault();
      try {
        const payload = {
          period_month: document.getElementById('wfMonth').value,
          appliance_category: document.getElementById('wfCategory').value,
          gross_billed_inr: Number(document.getElementById('wfGross').value),
          discounts_refunds_inr: Number(document.getElementById('wfDiscounts').value),
          parts_cogs_inr: Number(document.getElementById('wfCogs').value),
          tech_payout_inr: Number(document.getElementById('wfTechPayout').value),
          warranty_reserve_inr: Number(document.getElementById('wfWarranty').value),
          gateway_fees_inr: Number(document.getElementById('wfGateway').value),
          upsert: Boolean(document.getElementById('wfUpsert').checked),
        };
        const res = await apiRequest('/waterfalls', {
          method: 'POST',
          body: JSON.stringify(payload),
        });
        renderWaterfallSteps(
          res.steps,
          `${res.waterfall.appliance_category} Waterfall (${res.waterfall.period_month})`
        );
        showAlert(
          `Waterfall ${res.waterfall.waterfall_ref} ${res.action}: Contribution Margin ${res.waterfall.contribution_margin_pct}%.`
        );
        await refreshDashboard();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('techEconForm')?.addEventListener('submit', async (evt) => {
      evt.preventDefault();
      try {
        const payload = {
          technician_id: Number(document.getElementById('techId').value),
          period_month: document.getElementById('techMonth').value,
          jobs_completed: Number(document.getElementById('techJobs').value),
          gross_revenue_inr: Number(document.getElementById('techGrossRev').value),
          incentive_payout_inr: Number(document.getElementById('techIncentive').value),
          rework_cost_inr: Number(document.getElementById('techRework').value),
          onboarding_cac_inr: Number(document.getElementById('techOnboardCac').value),
          upsert: Boolean(document.getElementById('techUpsert').checked),
        };
        const res = await apiRequest('/tech-economics', {
          method: 'POST',
          body: JSON.stringify(payload),
        });
        showAlert(
          `Unit economics ${res.unit_economics.econ_ref} ${res.action}: ${formatInr(res.unit_economics.net_margin_per_job_inr)}/job, payback ${res.unit_economics.payback_months} mo.`
        );
        await refreshDashboard();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('snapshotsBody')?.addEventListener('click', async (evt) => {
      const btn = evt.target.closest('[data-delete-snapshot]');
      if (!btn) return;
      const id = btn.getAttribute('data-delete-snapshot');
      try {
        const res = await apiRequest(`/cohorts/snapshots/${id}`, { method: 'DELETE' });
        showAlert(`Deleted snapshot ${res.snapshot_ref}.`);
        await refreshDashboard();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('waterfallsBody')?.addEventListener('click', async (evt) => {
      const btn = evt.target.closest('[data-inspect-wf]');
      if (!btn) return;
      const id = btn.getAttribute('data-inspect-wf');
      try {
        const res = await apiRequest(`/waterfalls/${id}`);
        renderWaterfallSteps(
          res.steps,
          `${res.waterfall.appliance_category} Waterfall (${res.waterfall.period_month})`
        );
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('loadCurveBtn')?.addEventListener('click', async () => {
      const month = document.getElementById('curveMonthInput')?.value;
      if (!month) {
        showAlert('Select a cohort month (YYYY-MM) to plot the retention curve.', true);
        return;
      }
      const channel = document.getElementById('curveChannelSelect')?.value || '';
      try {
        const qs = `?cohort_month=${encodeURIComponent(month)}${
          channel ? `&acquisition_channel=${encodeURIComponent(channel)}` : ''
        }`;
        const res = await apiRequest(`/cohorts/retention-curve${qs}`);
        renderRetentionCurve(res);
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('refreshAllBtn')?.addEventListener('click', refreshDashboard);
    document.getElementById('globalMonthFilter')?.addEventListener('change', refreshDashboard);
    document.getElementById('exportCohortsBtn')?.addEventListener('click', () => downloadCsv('cohorts'));
    document.getElementById('exportWaterfallsBtn')?.addEventListener('click', () => downloadCsv('waterfalls'));
  }

  document.addEventListener('DOMContentLoaded', () => {
    const defMonth = currentMonthStr();
    ['cohortMonth', 'wfMonth', 'techMonth', 'curveMonthInput'].forEach((id) => {
      const el = document.getElementById(id);
      if (el && !el.value) el.value = defMonth;
    });
    wireEvents();
    refreshDashboard();
  });
})();
