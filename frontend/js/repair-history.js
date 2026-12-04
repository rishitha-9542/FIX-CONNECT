/**
 * Customer Repair History, 30-Day Warranty Portfolio & Certificate Verification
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

  let portfolioCache = null;

  function renderSpotlight(repairs) {
    const card = document.getElementById('warrantySpotlightCard');
    if (!card) return;

    if (!repairs || !repairs.length) {
      card.innerHTML = `
        <div class="text-center py-4 text-muted">
          No completed repair records yet. Completed bookings automatically appear here with 30-day warranty coverage.
        </div>
      `;
      return;
    }

    const activeFirst = repairs.find((r) => r.warranty_status?.is_warranty_active) || repairs[0];
    const ws = activeFirst.warranty_status || {};
    const isActive = Boolean(ws.is_warranty_active);
    const badgeCls = isActive ? 'bg-success text-white' : 'bg-secondary text-white';
    const badgeLabel = isActive ? 'ACTIVE WARRANTY' : 'WARRANTY EXPIRED';
    const certBtnLabel = activeFirst.certificate ? 'View Certificate' : 'Issue Certificate';

    card.innerHTML = `
      <div class="d-flex justify-content-between align-items-center pb-3 mb-4 border-bottom flex-wrap gap-2">
        <div>
          <span class="badge ${badgeCls} fw-bold">${badgeLabel}</span>
          <h4 class="fw-bold text-dark mt-1 mb-0">${esc(activeFirst.device_category)} ${esc(activeFirst.device_model || '')}</h4>
          <div class="text-muted small">Booking Reference: <strong class="font-monospace text-dark">${esc(activeFirst.booking_id)}</strong></div>
        </div>
        <div class="d-flex gap-2 align-items-center">
          <button type="button" class="btn btn-sm btn-outline-primary" data-cert-booking="${esc(activeFirst.booking_id)}">
            <i class="bi bi-patch-check me-1"></i>${certBtnLabel}
          </button>
          <span class="badge bg-light text-dark border p-2">Remaining: <strong>${esc(ws.days_remaining ?? 0)} Days</strong></span>
        </div>
      </div>

      <div class="row g-4 mb-4">
        <div class="col-md-4">
          <div class="p-3 bg-light rounded">
            <span class="text-muted small d-block">Issue Fixed</span>
            <strong class="text-dark">${esc(activeFirst.problem_fixed || 'Appliance Repair')}</strong>
          </div>
        </div>
        <div class="col-md-4">
          <div class="p-3 bg-light rounded">
            <span class="text-muted small d-block">Completed Date</span>
            <strong class="text-dark">${esc((activeFirst.completed_at || '').slice(0, 10) || 'N/A')}</strong>
          </div>
        </div>
        <div class="col-md-4">
          <div class="p-3 bg-light rounded">
            <span class="text-muted small d-block">Valid Until</span>
            <strong class="${isActive ? 'text-success' : 'text-muted'}">${esc(activeFirst.warranty_valid_until || 'N/A')}</strong>
          </div>
        </div>
      </div>

      <div class="d-flex flex-column flex-md-row justify-content-between align-items-md-center pt-3 border-top gap-3">
        <div class="small text-muted">${esc(ws.guarantee_terms || '100% Free Doorstep Re-Inspection & Labor within 30 days')}</div>
        <button type="button" class="fc-btn fc-btn-danger" data-repeat-booking="${esc(activeFirst.booking_id)}" data-repeat-device="${esc(activeFirst.device_category)}">
          <i class="bi bi-arrow-repeat"></i> Report Same Problem
        </button>
      </div>
    `;
  }

  function renderRepairsTable(repairs) {
    const tbody = document.getElementById('repairsHistoryTbody');
    if (!tbody) return;
    if (!repairs.length) {
      tbody.innerHTML = '<tr><td colspan="7" class="text-center py-4 text-muted">No repair records found.</td></tr>';
      return;
    }

    tbody.innerHTML = repairs.map((r) => {
      const ws = r.warranty_status || {};
      const active = Boolean(ws.is_warranty_active);
      const badge = active
        ? `<span class="badge bg-success text-white">Active (${esc(ws.days_remaining)}d left)</span>`
        : '<span class="badge bg-secondary-subtle text-secondary">Expired</span>';

      return `
        <tr>
          <td class="font-monospace fw-bold text-primary">${esc(r.booking_id)}</td>
          <td>
            <strong>${esc(r.device_category)}</strong>
            <div class="text-muted small">${esc(r.device_model || r.parts_replaced || '')}</div>
          </td>
          <td>${esc(r.technician_name || 'Tech #' + r.technician_id)}</td>
          <td>${esc((r.completed_at || '').slice(0, 10) || 'N/A')}</td>
          <td>${badge}</td>
          <td class="fw-bold text-dark">INR ${Number(r.total_amount || 0).toFixed(2)}</td>
          <td class="text-end">
            <div class="btn-group btn-group-sm">
              <button type="button" class="btn btn-outline-primary" data-cert-booking="${esc(r.booking_id)}">Certificate</button>
              <button type="button" class="btn btn-outline-danger" data-repeat-booking="${esc(r.booking_id)}" data-repeat-device="${esc(r.device_category)}">Repeat Issue</button>
            </div>
          </td>
        </tr>
      `;
    }).join('');
  }

  function renderClaimsTable(claims) {
    const tbody = document.getElementById('warrantyClaimsTbody');
    if (!tbody) return;
    if (!claims.length) {
      tbody.innerHTML = '<tr><td colspan="6" class="text-center py-4 text-muted">No warranty claims filed.</td></tr>';
      return;
    }
    tbody.innerHTML = claims.map((c) => `
      <tr>
        <td class="font-monospace fw-bold">${esc(c.claim_id)}</td>
        <td>${esc(c.original_booking_id)}</td>
        <td>${esc(c.symptom || c.description)}</td>
        <td class="font-monospace">${esc(c.revisit_booking_id || 'Pending')}</td>
        <td><span class="badge bg-info-subtle text-info fw-bold">${esc(c.status)}</span></td>
        <td class="text-muted small">${esc((c.events || []).length)} event(s)</td>
      </tr>
    `).join('');
  }

  async function loadPortfolio() {
    try {
      const res = await FCAPI.get('/warranty/portfolio');
      const data = res?.data || {};
      portfolioCache = data;
      const summary = data.summary || {};

      document.getElementById('kpiTotalRepairs').textContent = summary.total_repairs ?? 0;
      document.getElementById('kpiActiveWarranties').textContent = summary.active_warranties ?? 0;
      document.getElementById('kpiWarrantyClaims').textContent = summary.total_claims ?? 0;
      document.getElementById('kpiCertificatesIssued').textContent = summary.issued_certificates ?? 0;

      renderSpotlight(data.repairs || []);
      renderRepairsTable(data.repairs || []);
      renderClaimsTable(data.claims || []);
    } catch (err) {
      const tbody = document.getElementById('repairsHistoryTbody');
      if (tbody) tbody.innerHTML = `<tr><td colspan="7" class="text-center py-4 text-danger">${esc(err.message || 'Failed to load repair portfolio')}</td></tr>`;
    }
  }

  async function issueOrVerifyCertificate(bookingId) {
    const out = document.getElementById('certificateModalBody');
    const modalEl = document.getElementById('certificateModal');
    if (!out || !modalEl) return;

    out.innerHTML = '<div class="text-center py-3 text-muted">Generating / verifying certificate...</div>';
    bootstrap.Modal.getOrCreateInstance(modalEl).show();

    try {
      const issued = await FCAPI.post(`/warranty/certificates/${encodeURIComponent(bookingId)}`, {});
      const cert = issued?.data || {};
      const verified = await FCAPI.get(`/warranty/certificates/${encodeURIComponent(cert.certificate_id)}/verify`);
      const v = verified?.data || cert;

      out.innerHTML = `
        <div class="p-3 border rounded bg-light">
          <div class="d-flex justify-content-between align-items-center mb-2">
            <strong class="font-monospace text-primary">${esc(v.certificate_id)}</strong>
            <span class="badge ${v.hash_verified ? 'bg-success' : 'bg-danger'}">${v.hash_verified ? 'HASH VERIFIED' : 'INVALID DIGEST'}</span>
          </div>
          <div class="small mb-1">Booking: <strong>${esc(v.booking_id)}</strong> • Device: ${esc(v.device_category)}</div>
          <div class="small mb-1">Parts Covered: ${esc(v.parts_covered)}</div>
          <div class="small mb-1">Expires: ${esc((v.expires_at || '').slice(0, 10))} (${esc(v.days_remaining)} days remaining)</div>
          <div class="small text-muted text-break mt-2">Digest: <code>${esc(v.certificate_hash)}</code></div>
        </div>
      `;
      await loadPortfolio();
    } catch (err) {
      out.innerHTML = `<div class="alert alert-danger">${esc(err.message || 'Unable to verify certificate')}</div>`;
    }
  }

  function openRepeatModal(bookingId, deviceLabel) {
    document.getElementById('repJobId').value = bookingId;
    document.getElementById('repJobIdLabel').textContent = bookingId;
    document.getElementById('repDeviceLabel').textContent = deviceLabel || 'Appliance';
    FCUtils.openModal('repeatProblemModal');
  }

  async function submitRepeatProblem(event) {
    event.preventDefault();
    const bookingId = document.getElementById('repJobId').value;
    const description = document.getElementById('repDesc').value.trim();
    if (!bookingId || !description) return;

    try {
      const res = await FCAPI.post('/complaints/repeat-problem', {
        booking_id: bookingId,
        description,
      });
      const claimId = res?.data?.claim_id || '';
      FCUtils.closeModal('repeatProblemModal');
      FCUtils.showToast(`Zero-fee revisit approved (${claimId})`, 'success');
      await loadPortfolio();
    } catch (err) {
      FCUtils.showToast(err.message || 'Failed to file repeat warranty claim', 'danger');
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    document.getElementById('repeatProblemForm')?.addEventListener('submit', submitRepeatProblem);
    document.addEventListener('click', (event) => {
      const certBtn = event.target.closest('button[data-cert-booking]');
      if (certBtn) {
        issueOrVerifyCertificate(certBtn.getAttribute('data-cert-booking'));
        return;
      }
      const repBtn = event.target.closest('button[data-repeat-booking]');
      if (repBtn) {
        openRepeatModal(
          repBtn.getAttribute('data-repeat-booking'),
          repBtn.getAttribute('data-repeat-device')
        );
      }
    });
    loadPortfolio();
  });
})();
