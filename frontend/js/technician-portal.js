/**
 * Technician Portal Controller (Requests, Completed Jobs, Earnings, Reviews, Service Areas)
 */

(function () {
  const esc = (val) => {
    const str = val === null || val === undefined ? '' : String(val);
    return str
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  };

  async function initRequestsPage() {
    const container = document.getElementById('requestsListContainer');
    if (!container) return;

    const auth = await FixConnectApi.auth.requireAuth('TECHNICIAN');
    if (!auth) return;

    try {
      const res = await FixConnectApi.technician.getRequests();
      const items = res?.data || [];
      if (!items.length) {
        container.innerHTML = `
          <div class="fc-card p-5 text-center text-muted">
            No incoming booking requests right now. Toggle duty ON from your dashboard to receive dispatches.
          </div>
        `;
        return;
      }

      container.innerHTML = items.map((b) => `
        <div class="fc-card p-4 shadow-sm">
          <div class="d-flex justify-content-between align-items-center mb-3 flex-wrap gap-2">
            <div>
              <span class="badge bg-primary text-white me-2">${esc(b.status)}</span>
              <strong class="font-monospace text-primary">${esc(b.id)}</strong>
            </div>
            <span class="text-muted small">${esc(b.booking_date)} • ${esc(b.time_slot)}</span>
          </div>
          <h5 class="fw-bold mb-1">${esc(b.device_category)} ${esc(b.device_brand || '')}</h5>
          <p class="text-secondary small mb-3">${esc(b.problem_description)}</p>
          <div class="row g-2 mb-3 small text-muted">
            <div class="col-md-6">Customer: <strong class="text-dark">${esc(b.customer_name || 'Customer')}</strong></div>
            <div class="col-md-6">Area: <strong class="text-dark">${esc(b.customer_area || '')} (${esc(b.customer_pincode || '')})</strong></div>
          </div>
          <div class="d-flex justify-content-end gap-2 pt-3 border-top">
            <button type="button" class="fc-btn fc-btn-outline-danger fc-btn-sm" data-reject-id="${esc(b.id)}">Reject Request</button>
            <button type="button" class="fc-btn fc-btn-success fc-btn-sm" data-accept-id="${esc(b.id)}">Accept Booking Request</button>
          </div>
        </div>
      `).join('');
    } catch (err) {
      container.innerHTML = `<div class="alert alert-danger">${esc(err.message || 'Failed to load requests')}</div>`;
    }
  }

  async function initCompletedJobsPage() {
    const tbody = document.getElementById('completedJobsTbody');
    if (!tbody) return;

    const auth = await FixConnectApi.auth.requireAuth('TECHNICIAN');
    if (!auth) return;

    try {
      const res = await FCAPI.get('/technician/completed-jobs');
      const items = res?.data?.completed_jobs || [];
      const countBadge = document.getElementById('completedJobsCountBadge');
      if (countBadge) countBadge.textContent = `Completed Repairs: ${res?.data?.total ?? items.length}`;

      if (!items.length) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center py-4 text-muted">No completed repairs logged yet.</td></tr>';
        return;
      }

      tbody.innerHTML = items.map((j) => `
        <tr>
          <td class="font-monospace fw-bold text-primary">${esc(j.id)}</td>
          <td><strong>${esc(j.customer_name || 'Customer')}</strong><div class="text-muted small">${esc(j.customer_area || '')}</div></td>
          <td><strong>${esc(j.device_category)}</strong><div class="text-muted small">${esc(j.problem_description)}</div></td>
          <td>${esc((j.updated_at || j.booking_date || '').slice(0, 10))}</td>
          <td class="fw-bold">INR ${Number(j.total_amount || 0).toFixed(2)}</td>
          <td><span class="badge bg-success text-white">30-Day Warranty</span></td>
          <td><span class="badge bg-success-subtle text-success">${esc(j.status)}</span></td>
        </tr>
      `).join('');
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="7" class="text-center py-4 text-danger">${esc(err.message || 'Unable to load completed jobs')}</td></tr>`;
    }
  }

  async function initEarningsPage() {
    const grossEl = document.getElementById('earnGrossTotal');
    if (!grossEl) return;

    const auth = await FixConnectApi.auth.requireAuth('TECHNICIAN');
    if (!auth) return;

    try {
      const res = await FixConnectApi.technician.getEarnings();
      const d = res?.data || {};
      grossEl.textContent = `INR ${Number(d.net_payout || 0).toFixed(2)}`;
      const inspEl = document.getElementById('earnInspectionFees');
      if (inspEl) inspEl.textContent = `INR ${Number(d.total_inspection_fees || 0).toFixed(2)}`;
      const repEl = document.getElementById('earnRepairLabor');
      if (repEl) repEl.textContent = `INR ${Number(d.total_gross_earnings || d.net_payout || 0).toFixed(2)}`;
    } catch (err) {
      FCUtils.showToast(err.message || 'Unable to load earnings ledger', 'danger');
    }
  }

  async function initReviewsPage() {
    const listEl = document.getElementById('techReceivedReviewsList');
    if (!listEl) return;

    const auth = await FixConnectApi.auth.requireAuth('TECHNICIAN');
    if (!auth) return;

    try {
      const res = await FCAPI.get('/technician/reviews');
      const d = res?.data || {};
      const badge = document.getElementById('techReviewsSummaryBadge');
      if (badge) badge.textContent = `Average: ${Number(d.average_rating || 5).toFixed(1)} ★ (${d.reviews_count ?? 0} Reviews)`;

      const reviews = d.reviews || [];
      if (!reviews.length) {
        listEl.innerHTML = '<div class="text-muted small">No customer reviews received yet.</div>';
        return;
      }

      listEl.innerHTML = reviews.map((r) => `
        <div class="p-3 bg-light rounded border">
          <div class="d-flex justify-content-between align-items-center mb-2">
            <strong class="text-dark">Booking ${esc(r.booking_id)}</strong>
            <span class="badge bg-warning text-dark">${esc(r.rating)} / 5 ★</span>
          </div>
          <p class="small text-secondary mb-0">${esc(r.comment || 'Customer submitted verified rating.')}</p>
        </div>
      `).join('');
    } catch (err) {
      listEl.innerHTML = `<div class="text-danger small">${esc(err.message || 'Failed to load reviews')}</div>`;
    }
  }

  async function initServiceAreasPage() {
    const baseInput = document.getElementById('srvBaseAreaInput');
    if (!baseInput) return;

    const auth = await FixConnectApi.auth.requireAuth('TECHNICIAN');
    if (!auth) return;

    try {
      const res = await FCAPI.get('/technician/service-areas');
      const d = res?.data || {};
      baseInput.value = d.base_area || '';
      const cityInput = document.getElementById('srvCityInput');
      if (cityInput) cityInput.value = d.city || 'Vijayawada';
      const radiusInput = document.getElementById('srvRadiusInput');
      if (radiusInput) radiusInput.value = d.service_radius_km ?? 10;

      const activeSkills = new Set((d.skills || []).map((s) => s.toLowerCase()));
      document.querySelectorAll('input[data-skill-name]').forEach((cb) => {
        cb.checked = activeSkills.has(cb.getAttribute('data-skill-name').toLowerCase());
      });
    } catch (err) {
      FCUtils.showToast(err.message || 'Unable to load coverage settings', 'danger');
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    let pendingRejectId = null;

    document.addEventListener('click', async (event) => {
      const acc = event.target.closest('button[data-accept-id]');
      if (acc) {
        const id = acc.getAttribute('data-accept-id');
        try {
          await FixConnectApi.technician.acceptRequest(id);
          FCUtils.showToast(`Accepted booking ${id}`, 'success');
          await initRequestsPage();
        } catch (err) {
          FCUtils.showToast(err.message || 'Accept failed', 'danger');
        }
        return;
      }

      const rej = event.target.closest('button[data-reject-id]');
      if (rej) {
        pendingRejectId = rej.getAttribute('data-reject-id');
        const refEl = document.getElementById('rejBookingRef');
        if (refEl) refEl.textContent = pendingRejectId;
        FCUtils.openModal('rejectReasonModal');
      }
    });

    document.getElementById('rejectReasonForm')?.addEventListener('submit', async (event) => {
      event.preventDefault();
      if (!pendingRejectId) return;
      const checked = document.querySelector('input[name="rejReason"]:checked');
      const reason = checked ? checked.value : 'Technician unavailable';
      try {
        await FixConnectApi.technician.rejectRequest(pendingRejectId, reason);
        FCUtils.closeModal('rejectReasonModal');
        FCUtils.showToast(`Declined booking ${pendingRejectId}`, 'info');
        await initRequestsPage();
      } catch (err) {
        FCUtils.showToast(err.message || 'Reject failed', 'danger');
      }
    });

    document.getElementById('saveCoverageBtn')?.addEventListener('click', async () => {
      const skills = Array.from(document.querySelectorAll('input[data-skill-name]:checked')).map((el) =>
        el.getAttribute('data-skill-name')
      );
      const payload = {
        base_area: document.getElementById('srvBaseAreaInput')?.value.trim() || '',
        city: document.getElementById('srvCityInput')?.value.trim() || 'Vijayawada',
        service_radius_km: Number(document.getElementById('srvRadiusInput')?.value || 10),
        skills,
      };
      try {
        await FCAPI.put('/technician/service-areas', payload);
        FCUtils.showToast('Coverage areas and skills persisted to database', 'success');
      } catch (err) {
        FCUtils.showToast(err.message || 'Unable to save settings', 'danger');
      }
    });

    initRequestsPage();
    initCompletedJobsPage();
    initEarningsPage();
    initReviewsPage();
    initServiceAreasPage();
  });
})();
