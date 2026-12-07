/**
 * FIXCONNECT - Customer Multi-Option Quote Comparison & Negotiation Controller
 * Wired exclusively to /api/quote-negotiation/* endpoints (zero mockData / appState).
 */
(function () {
  'use strict';

  let activeBundle = null;
  let counterModalInstance = null;

  function resolveQuoteApiBase() {
    if (typeof window === 'undefined') return 'http://127.0.0.1:5000/api/quote-negotiation';
    const origin = window.location.origin;
    if (!origin || origin === 'null' || window.location.protocol === 'file:') {
      return 'http://127.0.0.1:5000/api/quote-negotiation';
    }
    return `${origin}/api/quote-negotiation`;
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

  async function apiRequest(path, options = {}) {
    const response = await fetch(`${resolveQuoteApiBase()}${path}`, {
      ...options,
      credentials: 'include',
      headers: { ...getAuthHeaders(), ...(options.headers || {}) },
    });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok || payload.success === false) {
      throw new Error(payload.message || `Request failed (${response.status})`);
    }
    return payload.data;
  }

  function showAlert(message, type = 'info') {
    const box = document.getElementById('qnAlertBox');
    if (!box) return;
    box.className = `alert alert-${type}`;
    box.textContent = message;
    box.classList.remove('d-none');
  }

  function hideAlert() {
    const box = document.getElementById('qnAlertBox');
    if (box) box.classList.add('d-none');
  }

  function isTerminalStatus(status) {
    return ['LOCKED', 'DEFERRED_INSPECTION_ONLY', 'REJECTED', 'EXPIRED'].includes(status);
  }

  function renderBundleOverview(bundle) {
    document.getElementById('qnBundleTitle').textContent =
      `${bundle.bundle_ref} • Booking ${bundle.booking_id}`;
    document.getElementById('qnDiagnosisSummary').textContent =
      bundle.diagnosis_summary || 'Diagnostic findings recorded.';
    document.getElementById('qnCategoryParts').textContent =
      `${bundle.appliance_category} (${bundle.parts_count} part${bundle.parts_count > 1 ? 's' : ''})`;
    document.getElementById('qnTaxInspection').textContent =
      `${Number(bundle.gst_rate_pct || 18).toFixed(0)}% GST • INR ${Number(bundle.inspection_fee_inr || 199).toFixed(0)} Credit`;
    document.getElementById('qnExpiresAt').textContent =
      bundle.expires_at ? bundle.expires_at.slice(0, 16).replace('T', ' ') : '-';

    const statusBadge = document.getElementById('bundleStatusBadge');
    statusBadge.textContent = `Status: ${bundle.status}`;

    const disableActions = isTerminalStatus(bundle.status);
    const deferBtn = document.getElementById('btnDeferInspectionOnly');
    const rejectBtn = document.getElementById('btnRejectBundle');
    if (deferBtn) deferBtn.disabled = disableActions;
    if (rejectBtn) rejectBtn.disabled = disableActions;
  }

  function renderTierCards(bundle, comparison) {
    const grid = document.getElementById('tierComparisonGrid');
    if (!grid) return;

    const tiers = bundle.tiers || [];
    if (!tiers.length) {
      grid.innerHTML = '<div class="col-12"><div class="fc-card p-4 text-center text-muted">No quote tiers available for this bundle.</div></div>';
      return;
    }

    const compByCode = {};
    (comparison?.comparisons || []).forEach((c) => {
      compByCode[c.tier_code] = c;
    });
    const terminal = isTerminalStatus(bundle.status);

    grid.innerHTML = tiers
      .map((tier) => {
        const comp = compByCode[tier.tier_code] || {};
        const isLocked = bundle.locked_tier_id === tier.id;
        const cardCls = isLocked
          ? 'qn-tier-card qn-tier-locked'
          : tier.is_recommended
            ? 'qn-tier-card qn-tier-recommended'
            : 'qn-tier-card';

        const badge = isLocked
          ? '<span class="badge bg-success">LOCKED TIER</span>'
          : tier.is_recommended
            ? '<span class="badge bg-primary">RECOMMENDED</span>'
            : `<span class="badge bg-light text-dark border">${escapeHtml(tier.status)}</span>`;

        const savingsLine =
          Number(comp.savings_vs_oem_inr || 0) > 0
            ? `<div class="text-success small fw-semibold mt-1">Save ${escapeHtml(formatInr(comp.savings_vs_oem_inr))} (${Number(comp.savings_pct_vs_oem || 0).toFixed(1)}%) vs OEM</div>`
            : '<div class="text-muted small mt-1">Factory original benchmark tier</div>';

        return `
          <div class="col-12 col-md-6 col-xl-4">
            <div class="${cardCls}">
              <div>
                <div class="d-flex justify-content-between align-items-start gap-2 mb-2">
                  <div>
                    <div class="small text-uppercase fw-bold text-muted">${escapeHtml(tier.tier_code)}</div>
                    <h4 class="fw-bold mb-0">${escapeHtml(tier.tier_label)}</h4>
                  </div>
                  ${badge}
                </div>
                <p class="small text-secondary mb-2">${escapeHtml(tier.parts_description)}</p>
                <div class="d-flex flex-wrap gap-2 mb-3">
                  <span class="badge bg-info-subtle text-info-emphasis">${escapeHtml(tier.warranty_days)}d Warranty</span>
                  <span class="badge bg-secondary-subtle text-secondary-emphasis">${escapeHtml(tier.estimated_turnaround_hours)}h Turnaround</span>
                </div>

                <div class="mb-3">
                  <div class="qn-line"><span>Base Parts (${escapeHtml(tier.parts_count)})</span><strong>${escapeHtml(formatInr(tier.base_parts_cost_inr))}</strong></div>
                  <div class="qn-line"><span>Multi-Part Discount (${Number(tier.bundle_discount_pct || 0).toFixed(1)}%)</span><span class="text-success">-${escapeHtml(formatInr(tier.bundle_discount_inr))}</span></div>
                  <div class="qn-line"><span>Labor Charges</span><strong>${escapeHtml(formatInr(tier.labor_cost_inr))}</strong></div>
                  <div class="qn-line"><span>Negotiated Discount</span><span class="text-success">-${escapeHtml(formatInr(tier.counter_discount_inr))}</span></div>
                  <div class="qn-line"><span>Taxable Subtotal</span><strong>${escapeHtml(formatInr(tier.taxable_subtotal_inr))}</strong></div>
                  <div class="qn-line"><span>GST (${Number(tier.gst_rate_pct || 18).toFixed(0)}%)</span><strong>${escapeHtml(formatInr(tier.gst_amount_inr))}</strong></div>
                  <div class="qn-line"><span>Booking Fee</span><span class="text-success fw-semibold">INR 0.00</span></div>
                  <div class="qn-line"><span>Inspection Fee Credit</span><span class="text-primary">-${escapeHtml(formatInr(tier.inspection_offset_inr))}</span></div>
                </div>

                <div class="p-3 rounded bg-light border mb-3">
                  <div class="small text-muted">Final Net Payable</div>
                  <div class="fs-4 fw-extrabold text-dark">${escapeHtml(formatInr(tier.net_payable_inr))}</div>
                  ${savingsLine}
                </div>
              </div>

              <div class="d-grid gap-2">
                <button
                  type="button"
                  class="fc-btn fc-btn-primary qn-lock-btn"
                  data-tier-id="${tier.id}"
                  ${terminal ? 'disabled' : ''}>
                  <i class="bi bi-lock-fill"></i> ${isLocked ? 'Locked & Approved' : 'Lock Tier & Approve Repair'}
                </button>
                <button
                  type="button"
                  class="fc-btn fc-btn-outline qn-counter-btn"
                  data-tier-id="${tier.id}"
                  data-tier-label="${escapeHtml(tier.tier_label)}"
                  data-subtotal="${escapeHtml(tier.taxable_subtotal_inr)}"
                  ${terminal ? 'disabled' : ''}>
                  <i class="bi bi-sliders"></i> Request Counter-Offer
                </button>
              </div>
            </div>
          </div>
        `;
      })
      .join('');

    grid.querySelectorAll('.qn-lock-btn').forEach((btn) => {
      btn.addEventListener('click', () => handleLockTier(Number(btn.dataset.tierId)));
    });
    grid.querySelectorAll('.qn-counter-btn').forEach((btn) => {
      btn.addEventListener('click', () => openCounterOfferModal(btn.dataset));
    });
  }

  function renderCounterOffers(offers) {
    const tbody = document.getElementById('counterOffersBody');
    if (!tbody) return;
    if (!offers || !offers.length) {
      tbody.innerHTML = '<tr><td colspan="5" class="text-muted text-center py-3">No counter-offers submitted yet.</td></tr>';
      return;
    }
    tbody.innerHTML = offers
      .map((co) => `
        <tr>
          <td>R${escapeHtml(co.round_number)}</td>
          <td>${escapeHtml(formatInr(co.proposed_subtotal_inr))}</td>
          <td>${Number(co.requested_discount_pct || 0).toFixed(2)}%</td>
          <td>${escapeHtml(formatInr(co.proposed_net_payable_inr))}</td>
          <td><span class="badge bg-secondary">${escapeHtml(co.status)}</span></td>
        </tr>
      `)
      .join('');
  }

  function renderRevisions(revisions) {
    const container = document.getElementById('revisionTimelineContainer');
    if (!container) return;
    if (!revisions || !revisions.length) {
      container.innerHTML = '<div class="text-muted small">No revision events logged yet.</div>';
      return;
    }
    container.innerHTML = revisions
      .map((rev) => `
        <div class="p-3 rounded border bg-light">
          <div class="d-flex justify-content-between align-items-center mb-1">
            <strong>R${escapeHtml(rev.revision_no)} • ${escapeHtml(rev.event_type)}</strong>
            <span class="small text-muted">${escapeHtml((rev.created_at || '').slice(0, 16).replace('T', ' '))}</span>
          </div>
          <div class="small text-secondary mb-1">${escapeHtml(rev.notes || 'Ledger entry recorded')}</div>
          <div class="small">
            Payable: <strong>${escapeHtml(formatInr(rev.final_payable_inr))}</strong>
            (GST: ${escapeHtml(formatInr(rev.gst_amount_inr))}, Offset: ${escapeHtml(formatInr(rev.inspection_offset_inr))})
          </div>
          <div class="qn-hash text-muted mt-1">Lock Hash: ${escapeHtml(rev.lock_hash)}</div>
        </div>
      `)
      .join('');
  }

  async function loadBundleDetails(bundleId) {
    hideAlert();
    const [bundle, comparison] = await Promise.all([
      apiRequest(`/bundles/${bundleId}`),
      apiRequest(`/bundles/${bundleId}/compare`),
    ]);
    activeBundle = bundle;
    renderBundleOverview(bundle);
    renderTierCards(bundle, comparison);
    renderCounterOffers(bundle.counter_offers || []);
    renderRevisions(bundle.revisions || []);
  }

  async function initializePage() {
    const params = new URLSearchParams(window.location.search);
    const paramBundleId = params.get('bundle_id');
    const paramBookingId = params.get('booking_id');
    const selector = document.getElementById('bundleSelector');

    try {
      const listData = await apiRequest('/bundles');
      const bundles = listData?.bundles || [];
      if (selector) {
        selector.innerHTML = bundles.length
          ? bundles
              .map(
                (b) =>
                  `<option value="${b.id}">${escapeHtml(b.bundle_ref)} (${escapeHtml(b.booking_id)} - ${escapeHtml(b.status)})</option>`
              )
              .join('')
          : '<option value="">No quote bundles available</option>';
      }

      let targetBundleId = paramBundleId ? Number(paramBundleId) : null;
      if (!targetBundleId && paramBookingId) {
        const byBooking = await apiRequest(`/bundles/by-booking/${encodeURIComponent(paramBookingId)}`);
        targetBundleId = byBooking?.id || null;
      }
      if (!targetBundleId && bundles.length) {
        targetBundleId = bundles[0].id;
      }

      if (targetBundleId) {
        if (selector) selector.value = String(targetBundleId);
        await loadBundleDetails(targetBundleId);
      } else {
        document.getElementById('tierComparisonGrid').innerHTML =
          '<div class="col-12"><div class="fc-card p-4 text-center text-muted">No multi-tier quote bundles found for your account yet.</div></div>';
      }
    } catch (err) {
      showAlert(err.message || 'Unable to load quote bundles. Please sign in as a customer.', 'warning');
    }
  }

  function openCounterOfferModal(dataset) {
    document.getElementById('coTierId').value = dataset.tierId;
    document.getElementById('coTierSummary').textContent =
      `${dataset.tierLabel} (Current Taxable Subtotal: ${formatInr(dataset.subtotal)})`;
    const previewBox = document.getElementById('coPreviewBox');
    if (previewBox) previewBox.classList.add('d-none');

    const modalEl = document.getElementById('counterOfferModal');
    if (modalEl && typeof bootstrap !== 'undefined') {
      counterModalInstance = bootstrap.Modal.getOrCreateInstance(modalEl);
      counterModalInstance.show();
    }
  }

  async function handlePreviewCounterOffer() {
    if (!activeBundle) return;
    const tierId = Number(document.getElementById('coTierId').value);
    const discountPct = Number(document.getElementById('coDiscountPct').value);
    const previewBox = document.getElementById('coPreviewBox');

    try {
      const preview = await apiRequest(
        `/bundles/${activeBundle.id}/tiers/${tierId}/counter-offer/preview`,
        {
          method: 'POST',
          body: JSON.stringify({ requested_discount_pct: discountPct }),
        }
      );
      previewBox.classList.remove('d-none');
      previewBox.innerHTML = `
        <div><strong>Proposed Subtotal:</strong> ${escapeHtml(formatInr(preview.proposed_subtotal_inr))}</div>
        <div><strong>18% GST:</strong> ${escapeHtml(formatInr(preview.proposed_gst_inr))}</div>
        <div><strong>Inspection Offset:</strong> -${escapeHtml(formatInr(preview.inspection_offset_inr))}</div>
        <div><strong>Projected Net Payable:</strong> ${escapeHtml(formatInr(preview.proposed_net_payable_inr))}</div>
        <div><strong>Guardrail Grade:</strong> ${escapeHtml(preview.feasibility_grade)} (${preview.is_feasible ? 'Allowed' : 'Blocked by margin floor'})</div>
      `;
    } catch (err) {
      previewBox.classList.remove('d-none');
      previewBox.textContent = err.message;
    }
  }

  async function handleSubmitCounterOffer(event) {
    event.preventDefault();
    if (!activeBundle) return;
    const tierId = Number(document.getElementById('coTierId').value);
    const discountPct = Number(document.getElementById('coDiscountPct').value);
    const note = document.getElementById('coCustomerNote').value.trim();

    try {
      await apiRequest(`/bundles/${activeBundle.id}/tiers/${tierId}/counter-offer`, {
        method: 'POST',
        body: JSON.stringify({ requested_discount_pct: discountPct, note }),
      });
      if (counterModalInstance) counterModalInstance.hide();
      showAlert('Counter-offer submitted and logged in the revision ledger.', 'success');
      await loadBundleDetails(activeBundle.id);
    } catch (err) {
      showAlert(err.message, 'danger');
    }
  }

  async function handleLockTier(tierId) {
    if (!activeBundle) return;
    try {
      const res = await apiRequest(`/bundles/${activeBundle.id}/lock`, {
        method: 'POST',
        body: JSON.stringify({ tier_id: tierId }),
      });
      showAlert(
        `Tier ${res.locked_tier.tier_code} locked! Final payable: ${formatInr(res.locked_tier.net_payable_inr)} (Lock Hash: ${res.lock_revision.lock_hash.slice(0, 16)}...)`,
        'success'
      );
      await loadBundleDetails(activeBundle.id);
    } catch (err) {
      showAlert(err.message, 'danger');
    }
  }

  async function handleDeferOrReject(decision) {
    if (!activeBundle) return;
    try {
      await apiRequest(`/bundles/${activeBundle.id}/defer`, {
        method: 'POST',
        body: JSON.stringify({
          decision,
          inspection_fee_inr: 199.0,
          reason: `Customer chose ${decision} via quote comparison portal`,
        }),
      });
      showAlert(
        `Repair ${decision.toLowerCase()}ed. Doorstep inspection fee is protected at INR 199.00 with zero repair penalty.`,
        'info'
      );
      await loadBundleDetails(activeBundle.id);
    } catch (err) {
      showAlert(err.message, 'danger');
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const selector = document.getElementById('bundleSelector');
    if (selector) {
      selector.addEventListener('change', () => {
        if (selector.value) loadBundleDetails(Number(selector.value));
      });
    }
    const refreshBtn = document.getElementById('refreshBundleBtn');
    if (refreshBtn) {
      refreshBtn.addEventListener('click', () => {
        if (activeBundle) loadBundleDetails(activeBundle.id);
        else initializePage();
      });
    }
    const previewBtn = document.getElementById('btnPreviewCounterOffer');
    if (previewBtn) previewBtn.addEventListener('click', handlePreviewCounterOffer);

    const coForm = document.getElementById('counterOfferForm');
    if (coForm) coForm.addEventListener('submit', handleSubmitCounterOffer);

    const deferBtn = document.getElementById('btnDeferInspectionOnly');
    if (deferBtn) deferBtn.addEventListener('click', () => handleDeferOrReject('DEFER'));

    const rejectBtn = document.getElementById('btnRejectBundle');
    if (rejectBtn) rejectBtn.addEventListener('click', () => handleDeferOrReject('REJECT'));

    initializePage();
  });
})();
