/**
 * FixConnect Admin - Customer Feedback, NPS Surveys & Review Moderation Workbench
 * Uses window.api (api.js), FCUtils (utils.js), and HTML escaping esc() with live REST CRUD.
 */
(function () {
  'use strict';

  function esc(val) {
    return String(val ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function showAlert(message, type = 'success') {
    const banner = document.getElementById('cfAlertBanner');
    if (banner) {
      banner.textContent = message;
      banner.className = `alert alert-${type === 'danger' ? 'danger' : 'success'} mb-3`;
      banner.style.display = 'block';
    }
    if (typeof FCUtils !== 'undefined' && typeof FCUtils.showToast === 'function') {
      FCUtils.showToast(esc(message), type === 'danger' ? 'danger' : 'success');
    }
  }

  function getCohortParam() {
    const val = document.getElementById('cfCohortMonthFilter')?.value?.trim();
    return val ? { cohort_month: val } : {};
  }

  function statusBadge(status) {
    const s = String(status || '').toUpperCase();
    const map = {
      APPROVED: 'bg-success-subtle text-success',
      RESOLVED: 'bg-success-subtle text-success',
      COMPENSATED: 'bg-info-subtle text-info',
      OUTREACH_IN_PROGRESS: 'bg-primary-subtle text-primary',
      PENDING_REVIEW: 'bg-warning-subtle text-warning',
      OPEN: 'bg-warning-subtle text-warning',
      FLAGGED: 'bg-danger-subtle text-danger',
      ESCALATED: 'bg-danger text-white',
      HIDDEN: 'bg-secondary text-white',
      CLOSED_UNREACHABLE: 'bg-secondary-subtle text-secondary',
    };
    const cls = map[s] || 'bg-light text-dark';
    return `<span class="badge ${cls} fw-semibold">${esc(s)}</span>`;
  }

  function priorityBadge(priority, slaBreached) {
    const p = String(priority || 'MEDIUM').toUpperCase();
    const cls = p === 'CRITICAL' ? 'bg-danger text-white' : p === 'HIGH' ? 'bg-warning text-dark' : 'bg-secondary text-white';
    const breach = slaBreached ? ' <span class="badge bg-danger ms-1">SLA BREACHED</span>' : '';
    return `<span class="badge ${cls}">${esc(p)}</span>${breach}`;
  }

  function renderAnalytics(overview) {
    const nps = overview.nps || {};
    const npsCi = nps.confidence_interval_95 || {};
    const csat = overview.csat || {};
    const dims = csat.dimension_averages || {};
    const mod = overview.moderation_summary || {};
    const det = overview.detractor_summary || {};
    const trends = overview.cohort_trends || {};

    document.getElementById('cfKpiNps').textContent = Number(nps.nps_score || 0).toFixed(1);
    document.getElementById('cfKpiNpsCi').textContent =
      `95% CI: [${Number(npsCi.lower || 0).toFixed(1)}, ${Number(npsCi.upper || 0).toFixed(1)}] (${nps.total_responses || 0} responses)`;

    document.getElementById('cfKpiCsat').textContent = Number(csat.mean || 0).toFixed(2);
    document.getElementById('cfKpiCsatCi').textContent =
      `95% CI: [${Number(csat.lower || 0).toFixed(2)}, ${Number(csat.upper || 0).toFixed(2)}]`;

    const pendingPlusFlagged = (mod.PENDING_REVIEW || 0) + (mod.FLAGGED || 0);
    document.getElementById('cfKpiModPending').textContent = String(pendingPlusFlagged);
    document.getElementById('cfKpiModBreakdown').textContent =
      `${mod.FLAGGED || 0} flagged · ${mod.APPROVED || 0} approved · ${mod.HIDDEN || 0} hidden`;

    document.getElementById('cfKpiDetractorOpen').textContent = String((det.open || 0) + (det.in_progress || 0));
    document.getElementById('cfKpiDetractorSla').textContent =
      `${det.sla_breached || 0} SLA breached · ${Number(det.recovery_rate_pct || 0).toFixed(1)}% recovered`;

    document.getElementById('cfDimPunctuality').textContent = Number(dims.punctuality || 0).toFixed(2);
    document.getElementById('cfDimCleanliness').textContent = Number(dims.cleanliness || 0).toFixed(2);
    document.getElementById('cfDimTransparency').textContent = Number(dims.transparency || 0).toFixed(2);
    document.getElementById('cfDimClarity').textContent = Number(dims.explanation_clarity || 0).toFixed(2);

    const tagsBox = document.getElementById('cfTopTagsBox');
    const tags = overview.top_tags || [];
    tagsBox.innerHTML = tags.length
      ? tags.map((t) => `<span class="badge bg-light text-dark border">${esc(t.tag)} (${esc(t.count)})</span>`).join('')
      : '<span class="small text-muted">No sentiment tags extracted yet.</span>';

    const comp = trends.comparison || {};
    const trendBadge = document.getElementById('cfTrendBadge');
    const dir = comp.trend_direction || 'INSUFFICIENT_DATA';
    trendBadge.textContent = comp.previous_cohort
      ? `${dir} (${Number(comp.delta_nps || 0) >= 0 ? '+' : ''}${Number(comp.delta_nps || 0).toFixed(1)} NPS)`
      : dir;

    const cohorts = trends.cohorts || [];
    const trendBody = document.getElementById('cfCohortTrendsBody');
    trendBody.innerHTML = cohorts.length
      ? cohorts
          .map(
            (c) => `
          <tr>
            <td><strong>${esc(c.cohort_month)}</strong></td>
            <td>${esc(c.response_count)}</td>
            <td>${esc(Number(c.nps_score).toFixed(1))}</td>
            <td>${esc(Number(c.rolling_3m_nps).toFixed(1))}</td>
            <td>${esc(Number(c.avg_weighted_csat).toFixed(2))}</td>
          </tr>`
          )
          .join('')
      : '<tr><td colspan="5" class="text-muted text-center py-3">No cohort survey data yet.</td></tr>';
  }

  function renderModerationQueue(tickets) {
    const tbody = document.getElementById('cfModerationBody');
    if (!tbody) return;
    tbody.innerHTML = tickets.length
      ? tickets
          .map((t) => {
            const terms = (t.flagged_terms || []).map((term) => `<span class="badge bg-danger-subtle text-danger me-1">${esc(term)}</span>`).join('');
            const comment = t.redacted_comment || t.review_comment || '(No written comment)';
            return `
              <tr>
                <td>
                  <strong class="font-monospace">${esc(t.ticket_ref)}</strong>
                  <div class="small text-muted">${esc(t.booking_id || '')}</div>
                </td>
                <td>
                  <div>NPS: <strong>${esc(t.nps_score ?? '-')}</strong></div>
                  <div class="small text-muted">Toxicity: ${esc(Number(t.toxicity_score || 0).toFixed(2))}</div>
                </td>
                <td>
                  ${t.review_title ? `<div class="fw-semibold small">${esc(t.review_title)}</div>` : ''}
                  <div class="small">${esc(comment)}</div>
                </td>
                <td>
                  <div class="small fw-semibold">${esc(t.reason_code)} ${t.auto_flagged ? '<span class="badge bg-warning text-dark">AUTO</span>' : ''}</div>
                  <div>${terms}</div>
                </td>
                <td>${statusBadge(t.status)}</td>
                <td class="text-end">
                  <button
                    type="button"
                    class="btn btn-sm btn-outline-primary cf-open-mod-btn"
                    data-ticket-id="${esc(t.id)}"
                    data-ticket-ref="${esc(t.ticket_ref)}"
                    data-status="${esc(t.status)}"
                    data-reason="${esc(t.reason_code)}"
                    data-notes="${esc(t.moderator_notes || '')}"
                  >Decide</button>
                </td>
              </tr>`;
          })
          .join('')
      : '<tr><td colspan="6" class="text-center py-4 text-muted">No moderation tickets match the filter.</td></tr>';
  }

  function renderDetractorRecoveries(recoveries) {
    const tbody = document.getElementById('cfDetractorBody');
    if (!tbody) return;
    tbody.innerHTML = recoveries.length
      ? recoveries
          .map((r) => {
            const compFormatted =
              typeof FCUtils !== 'undefined' && typeof FCUtils.formatINR === 'function'
                ? FCUtils.formatINR(r.compensation_inr || 0)
                : `INR ${Number(r.compensation_inr || 0).toFixed(2)}`;
            const slaStr =
              typeof FCUtils !== 'undefined' && typeof FCUtils.formatDate === 'function'
                ? FCUtils.formatDate(r.sla_due_at)
                : r.sla_due_at;
            return `
              <tr>
                <td>
                  <strong class="font-monospace">${esc(r.recovery_ref)}</strong>
                  <div class="small text-muted">${esc(r.booking_id)} · Tech #${esc(r.technician_id)}</div>
                </td>
                <td>
                  <div class="mb-1">NPS: <strong>${esc(r.nps_score)}</strong></div>
                  ${priorityBadge(r.priority, r.sla_breached)}
                </td>
                <td>
                  <div class="small">${esc(slaStr || '')}</div>
                  <div class="small text-muted">${esc(r.sla_due_at || '')}</div>
                </td>
                <td>
                  <div class="small">${esc(r.outreach_channel || 'Pending outreach')}</div>
                  <div class="small fw-semibold">${esc(compFormatted)}</div>
                </td>
                <td>${statusBadge(r.status)}</td>
                <td class="text-end">
                  <button
                    type="button"
                    class="btn btn-sm btn-outline-success cf-open-rec-btn"
                    data-rec-id="${esc(r.id)}"
                    data-rec-ref="${esc(r.recovery_ref)}"
                    data-status="${esc(r.status)}"
                    data-channel="${esc(r.outreach_channel || 'PHONE_CALL')}"
                    data-comp="${esc(r.compensation_inr || 0)}"
                    data-root="${esc(r.root_cause_category || '')}"
                    data-notes="${esc(r.resolution_notes || '')}"
                  >Resolve</button>
                </td>
              </tr>`;
          })
          .join('')
      : '<tr><td colspan="6" class="text-center py-4 text-muted">No detractor recovery cases found.</td></tr>';
  }

  function renderTechLeaderboard(rows) {
    const tbody = document.getElementById('cfTechLeaderboardBody');
    if (!tbody) return;
    tbody.innerHTML = rows.length
      ? rows
          .map((t) => {
            const tags = (t.top_tags || []).map((tag) => `<span class="badge bg-light text-dark border me-1">${esc(tag)}</span>`).join('');
            return `
              <tr>
                <td>
                  <strong>${esc(t.technician_name)}</strong>
                  <div class="small text-muted">${esc(t.specialty || '')}</div>
                </td>
                <td>${esc(t.response_count)}</td>
                <td><strong>${esc(Number(t.weighted_csat_avg || 0).toFixed(2))}</strong> / 5</td>
                <td>${esc(Number(t.nps_score || 0).toFixed(1))}</td>
                <td>${tags || '<span class="small text-muted">-</span>'}</td>
              </tr>`;
          })
          .join('')
      : '<tr><td colspan="5" class="text-center py-4 text-muted">No technician feedback records yet.</td></tr>';
  }

  function renderTemplates(templates) {
    const tbody = document.getElementById('cfTemplatesBody');
    if (!tbody) return;
    tbody.innerHTML = templates.length
      ? templates
          .map(
            (tpl) => `
          <tr>
            <td>
              <strong class="font-monospace">${esc(tpl.template_code)}</strong>
              <div class="small text-muted">${esc(tpl.title)} (NPS &le; ${esc(tpl.auto_detractor_threshold)})</div>
            </td>
            <td><span class="badge bg-light text-dark border">${esc(tpl.appliance_segment)}</span></td>
            <td>${tpl.is_active ? '<span class="badge bg-success-subtle text-success">ACTIVE</span>' : '<span class="badge bg-secondary">INACTIVE</span>'}</td>
            <td class="text-end">
              <div class="btn-group btn-group-sm">
                <button type="button" class="btn btn-outline-secondary cf-toggle-tpl-btn" data-id="${esc(tpl.id)}" data-active="${tpl.is_active ? '1' : '0'}">${tpl.is_active ? 'Pause' : 'Activate'}</button>
                <button type="button" class="btn btn-outline-danger cf-delete-tpl-btn" data-id="${esc(tpl.id)}">Delete</button>
              </div>
            </td>
          </tr>`
          )
          .join('')
      : '<tr><td colspan="4" class="text-center py-3 text-muted">No survey templates configured yet.</td></tr>';
  }

  async function loadAll() {
    try {
      const cohortParam = getCohortParam();
      const modStatus = document.getElementById('cfModStatusFilter')?.value || '';
      const recStatus = document.getElementById('cfDetractorStatusFilter')?.value || '';

      const [overviewRes, modRes, recRes, digestRes, tplRes] = await Promise.all([
        window.api.get('/customer-feedback/analytics/overview', cohortParam),
        window.api.get('/customer-feedback/moderation/queue', modStatus ? { status: modStatus } : {}),
        window.api.get('/customer-feedback/detractors', recStatus ? { status: recStatus } : {}),
        window.api.get('/customer-feedback/technician/digest', cohortParam),
        window.api.get('/customer-feedback/templates'),
      ]);

      renderAnalytics(overviewRes.data || {});
      renderModerationQueue((modRes.data && modRes.data.tickets) || []);
      renderDetractorRecoveries((recRes.data && recRes.data.recoveries) || []);
      renderTechLeaderboard((digestRes.data && digestRes.data.leaderboard) || []);
      renderTemplates((tplRes.data && tplRes.data.templates) || []);
    } catch (err) {
      showAlert(err.message || 'Failed to load customer feedback workbench.', 'danger');
    }
  }

  async function downloadCsv(dataset) {
    try {
      const cohort = document.getElementById('cfCohortMonthFilter')?.value?.trim();
      const qs = new URLSearchParams({ dataset, format: 'csv' });
      if (cohort) qs.set('cohort_month', cohort);
      const token = typeof sessionStorage !== 'undefined' ? sessionStorage.getItem('fixconnect_access_token') : null;
      const resp = await fetch(`${window.api.baseUrl}/customer-feedback/analytics/export?${qs.toString()}`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        credentials: 'include',
      });
      if (!resp.ok) {
        const body = await resp.json().catch(() => ({}));
        throw new Error(body.message || `Export failed (${resp.status})`);
      }
      const csvText = await resp.text();
      const blob = new Blob([csvText], { type: 'text/csv;charset=utf-8;' });
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = dataset === 'detractors' ? 'customer_feedback_detractors.csv' : 'customer_feedback_responses.csv';
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
      showAlert(`Exported ${dataset} CSV successfully.`);
    } catch (err) {
      showAlert(err.message || 'CSV export failed.', 'danger');
    }
  }

  function wireEvents() {
    document.getElementById('cfRefreshAllBtn')?.addEventListener('click', loadAll);
    document.getElementById('cfCohortMonthFilter')?.addEventListener('change', loadAll);
    document.getElementById('cfModStatusFilter')?.addEventListener('change', loadAll);
    document.getElementById('cfDetractorStatusFilter')?.addEventListener('change', loadAll);
    document.getElementById('cfExportResponsesCsvBtn')?.addEventListener('click', () => downloadCsv('responses'));
    document.getElementById('cfExportDetractorsCsvBtn')?.addEventListener('click', () => downloadCsv('detractors'));

    document.getElementById('cfTemplateForm')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await window.api.post('/customer-feedback/templates', {
          title: document.getElementById('cfTplTitle').value,
          appliance_segment: document.getElementById('cfTplSegment').value,
          auto_detractor_threshold: Number(document.getElementById('cfTplThreshold').value),
          nps_question: document.getElementById('cfTplQuestion').value,
          dimension_weights: {
            punctuality: Number(document.getElementById('cfW1').value),
            cleanliness: Number(document.getElementById('cfW2').value),
            transparency: Number(document.getElementById('cfW3').value),
            explanation_clarity: Number(document.getElementById('cfW4').value),
          },
        });
        document.getElementById('cfTplTitle').value = '';
        showAlert('Survey template created.');
        await loadAll();
      } catch (err) {
        showAlert(err.message || 'Failed to create survey template.', 'danger');
      }
    });

    document.getElementById('cfTemplatesBody')?.addEventListener('click', async (e) => {
      const toggleBtn = e.target.closest('.cf-toggle-tpl-btn');
      if (toggleBtn) {
        const id = Number(toggleBtn.dataset.id);
        const currentlyActive = toggleBtn.dataset.active === '1';
        try {
          await window.api.put(`/customer-feedback/templates/${id}`, { is_active: !currentlyActive });
          showAlert('Survey template status updated.');
          await loadAll();
        } catch (err) {
          showAlert(err.message, 'danger');
        }
        return;
      }
      const delBtn = e.target.closest('.cf-delete-tpl-btn');
      if (delBtn) {
        const id = Number(delBtn.dataset.id);
        try {
          await window.api.delete(`/customer-feedback/templates/${id}`);
          showAlert('Survey template deleted.');
          await loadAll();
        } catch (err) {
          showAlert(err.message, 'danger');
        }
      }
    });

    document.getElementById('cfModerationBody')?.addEventListener('click', (e) => {
      const btn = e.target.closest('.cf-open-mod-btn');
      if (!btn) return;
      document.getElementById('cfModTicketId').value = btn.dataset.ticketId;
      document.getElementById('cfModTicketSummary').textContent = `Ticket: ${btn.dataset.ticketRef}`;
      const statusSel = document.getElementById('cfModStatusSelect');
      statusSel.value = btn.dataset.status === 'PENDING_REVIEW' ? 'APPROVED' : btn.dataset.status;
      document.getElementById('cfModReasonSelect').value = btn.dataset.reason || 'NONE';
      document.getElementById('cfModNotes').value = btn.dataset.notes || '';
      document.getElementById('cfModApplyRedaction').checked = false;
      const modalEl = document.getElementById('cfModerationModal');
      if (modalEl && typeof bootstrap !== 'undefined') {
        bootstrap.Modal.getOrCreateInstance(modalEl).show();
      }
    });

    document.getElementById('cfModerationForm')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      const ticketId = document.getElementById('cfModTicketId').value;
      try {
        await window.api.post(`/customer-feedback/moderation/${ticketId}/decision`, {
          status: document.getElementById('cfModStatusSelect').value,
          reason_code: document.getElementById('cfModReasonSelect').value,
          moderator_notes: document.getElementById('cfModNotes').value,
          apply_redaction: document.getElementById('cfModApplyRedaction').checked,
        });
        const modalEl = document.getElementById('cfModerationModal');
        if (modalEl && typeof bootstrap !== 'undefined') {
          bootstrap.Modal.getOrCreateInstance(modalEl).hide();
        }
        showAlert('Review moderation decision saved.');
        await loadAll();
      } catch (err) {
        showAlert(err.message || 'Moderation update failed.', 'danger');
      }
    });

    document.getElementById('cfDetractorBody')?.addEventListener('click', (e) => {
      const btn = e.target.closest('.cf-open-rec-btn');
      if (!btn) return;
      document.getElementById('cfRecId').value = btn.dataset.recId;
      document.getElementById('cfRecSummary').textContent = `Recovery Case: ${btn.dataset.recRef}`;
      const st = btn.dataset.status;
      document.getElementById('cfRecStatus').value = st === 'OPEN' ? 'OUTREACH_IN_PROGRESS' : st;
      document.getElementById('cfRecChannel').value = btn.dataset.channel || 'PHONE_CALL';
      document.getElementById('cfRecCompensation').value = btn.dataset.comp || '0.00';
      document.getElementById('cfRecRootCause').value = btn.dataset.root || '';
      document.getElementById('cfRecNotes').value = btn.dataset.notes || '';
      document.getElementById('cfRecFollowUpNps').value = '';
      const modalEl = document.getElementById('cfDetractorModal');
      if (modalEl && typeof bootstrap !== 'undefined') {
        bootstrap.Modal.getOrCreateInstance(modalEl).show();
      }
    });

    document.getElementById('cfDetractorForm')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      const recId = document.getElementById('cfRecId').value;
      const followVal = document.getElementById('cfRecFollowUpNps').value;
      try {
        await window.api.post(`/customer-feedback/detractors/${recId}/resolve`, {
          status: document.getElementById('cfRecStatus').value,
          outreach_channel: document.getElementById('cfRecChannel').value,
          compensation_inr: Number(document.getElementById('cfRecCompensation').value || 0),
          follow_up_nps_score: followVal !== '' ? Number(followVal) : null,
          root_cause_category: document.getElementById('cfRecRootCause').value,
          resolution_notes: document.getElementById('cfRecNotes').value,
        });
        const modalEl = document.getElementById('cfDetractorModal');
        if (modalEl && typeof bootstrap !== 'undefined') {
          bootstrap.Modal.getOrCreateInstance(modalEl).hide();
        }
        showAlert('Detractor recovery case updated.');
        await loadAll();
      } catch (err) {
        showAlert(err.message || 'Detractor update failed.', 'danger');
      }
    });
  }

  document.addEventListener('DOMContentLoaded', async () => {
    wireEvents();
    if (window.api && window.api.auth && typeof window.api.auth.requireAuth === 'function') {
      const auth = await window.api.auth.requireAuth('ADMIN');
      if (!auth) return;
    }
    await loadAll();
  });
})();
