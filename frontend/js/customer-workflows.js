/**
 * FIXCONNECT - Customer Transaction & Support Workflows Controller
 * Powers live Inspections, Estimates (Approve / Repair Later), Internal Payments,
 * Complaints Filing, Notifications Center, Repair History, and Failure Handling.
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

  async function resolveBookingId(preferredStatuses = []) {
    const params = new URLSearchParams(window.location.search);
    const fromUrl = params.get('id');
    if (fromUrl) return { bookingId: fromUrl, bookings: [] };

    try {
      const res = await FixConnectApi.customer.getBookings();
      const bookings = res?.data || [];
      if (!bookings.length) return { bookingId: null, bookings: [] };

      const match = preferredStatuses.length
        ? bookings.find((b) => preferredStatuses.includes((b.status || '').toUpperCase()))
        : null;
      return { bookingId: (match || bookings[0]).id, bookings };
    } catch (_) {
      return { bookingId: null, bookings: [] };
    }
  }

  // =========================================================================
  // 1. Inspections Page
  // =========================================================================
  async function initInspectionsPage() {
    const card = document.getElementById('liveInspectionCard');
    if (!card) return;
    const auth = await FixConnectApi.auth.requireAuth('CUSTOMER');
    if (!auth) return;

    const { bookingId } = await resolveBookingId([
      'INSPECTION_COMPLETED',
      'ESTIMATE_GIVEN',
      'WAITING_FOR_APPROVAL',
      'INSPECTION_STARTED',
      'INSPECTING',
    ]);
    if (!bookingId) {
      card.innerHTML = '<div class="p-4 text-center text-muted">No active bookings or doorstep inspections found yet. <a href="find-service.html">Book a technician</a>.</div>';
      return;
    }

    try {
      const res = await FixConnectApi.inspections.get(bookingId);
      const insp = res?.data;
      if (!insp) throw new Error('Inspection not submitted yet');

      document.getElementById('inspBadgeId').textContent = `Booking: ${insp.booking_id} • Inspection #${insp.id}`;
      document.getElementById('inspDeviceHeader').textContent = insp.device_category || 'Home Appliance Inspection';
      document.getElementById('inspTimestamp').textContent = (insp.inspected_at || '').slice(0, 16).replace('T', ' ');
      document.getElementById('inspTechInfo').textContent = insp.technician_name || `Technician #${insp.technician_id}`;
      document.getElementById('inspDiagnosedProblem').textContent = insp.diagnosed_problem || 'Diagnosis recorded on site';
      document.getElementById('inspRootCause').textContent = insp.root_cause || 'Inspection analysis completed';
      document.getElementById('inspNotes').textContent = insp.technician_notes || insp.recommended_action || 'Proceed to estimate decision';
      document.getElementById('inspPartsCell').textContent = insp.required_parts || 'Standard consumables';
      document.getElementById('inspEstLink').href = `estimates.html?id=${encodeURIComponent(insp.booking_id)}`;
      document.getElementById('inspSidebarLink').href = `estimates.html?id=${encodeURIComponent(insp.booking_id)}`;
    } catch (err) {
      card.innerHTML = `<div class="p-4 text-center text-muted">${esc(err.message || 'Inspection report is awaiting technician submission on arrival.')}</div>`;
    }
  }

  // =========================================================================
  // 2. Estimates Page
  // =========================================================================
  async function initEstimatesPage() {
    const quoteCard = document.getElementById('liveEstimateCard');
    if (!quoteCard) return;
    const auth = await FixConnectApi.auth.requireAuth('CUSTOMER');
    if (!auth) return;

    const { bookingId } = await resolveBookingId(['ESTIMATE_GIVEN', 'WAITING_FOR_APPROVAL', 'INSPECTION_COMPLETED']);
    if (!bookingId) {
      quoteCard.innerHTML = '<div class="p-4 text-center text-muted">No repair estimates available yet.</div>';
      return;
    }

    try {
      const res = await FixConnectApi.estimates.get(bookingId);
      const est = res?.data;
      if (!est) throw new Error('Estimate not issued yet');

      document.getElementById('estBookingTitle').textContent = `Estimate for ${est.booking_id}`;
      document.getElementById('estSubtitle').textContent = `Issued at INR ${Number(est.inspection_fee || 199).toFixed(2)} doorstep diagnostic cap`;
      document.getElementById('estQuoteDate').textContent = (est.created_at || '').slice(0, 10);
      document.getElementById('estItemsContainer').innerHTML = `
        <div class="fc-estimate-line">
          <div><strong>1. Spare Parts Subtotal</strong></div>
          <div class="fw-bold text-dark fs-6">INR ${Number(est.parts_total || 0).toFixed(2)}</div>
        </div>
        <div class="fc-estimate-line">
          <div><strong>2. Certified Labor Subtotal</strong></div>
          <div class="fw-bold text-dark fs-6">INR ${Number(est.labor_total || 0).toFixed(2)}</div>
        </div>
        <div class="fc-estimate-line">
          <div><strong>3. Doorstep Inspection Fee</strong></div>
          <div class="fw-bold text-dark fs-6">INR ${Number(est.inspection_fee || 199).toFixed(2)}</div>
        </div>
        <div class="fc-estimate-line total">
          <div><span>Total Repair Estimate:</span></div>
          <div class="fs-4 fw-extrabold text-primary">INR ${Number(est.total_amount || 0).toFixed(2)}</div>
        </div>
      `;

      const approveBtn = document.getElementById('btnApproveEstimate');
      const deferBtn = document.getElementById('btnDeferEstimate');

      approveBtn?.addEventListener('click', async () => {
        try {
          await FixConnectApi.estimates.submitDecision(bookingId, 'APPROVE', 'Customer approved full estimate');
          document.getElementById('estApprovedTrackBtn').href = `track-booking.html?id=${encodeURIComponent(bookingId)}`;
          FCUtils.openModal('modalApproved');
        } catch (err) {
          FCUtils.showToast(err.message || 'Unable to approve estimate', 'danger');
        }
      });

      deferBtn?.addEventListener('click', async () => {
        try {
          await FixConnectApi.estimates.submitDecision(bookingId, 'REPAIR_LATER', 'Deferred repair; inspection fee only');
          document.getElementById('estPayInspectionBtn').href = `payments.html?id=${encodeURIComponent(bookingId)}&type=inspection_only`;
          FCUtils.openModal('modalDeferred');
        } catch (err) {
          FCUtils.showToast(err.message || 'Unable to defer estimate', 'danger');
        }
      });
    } catch (err) {
      quoteCard.innerHTML = `<div class="p-4 text-center text-muted">${esc(err.message || 'Estimate is pending technician submission.')}</div>`;
    }
  }

  // =========================================================================
  // 3. Internal Payments Page
  // =========================================================================
  async function initPaymentsPage() {
    const payBtn = document.getElementById('btnSimulatePay');
    if (!payBtn) return;
    const auth = await FixConnectApi.auth.requireAuth('CUSTOMER');
    if (!auth) return;

    const params = new URLSearchParams(window.location.search);
    const isInspectionOnly = params.get('type') === 'inspection_only';
    const { bookingId } = await resolveBookingId(['REPAIR_APPROVED', 'COMPLETED', 'CUSTOMER_DEFERRED', 'REPAIR_DEFERRED']);
    let payable = isInspectionOnly ? 199.0 : 0.0;

    if (bookingId) {
      try {
        const bRes = await FixConnectApi.bookings.get(bookingId);
        const bk = bRes?.data;
        if (bk) {
          document.getElementById('recBooking').textContent = bk.id;
          document.getElementById('recTech').textContent = bk.technician_name || 'Assigned Partner';
        }
        if (!isInspectionOnly) {
          const eRes = await FixConnectApi.estimates.get(bookingId);
          payable = Number(eRes?.data?.total_amount || 199.0);
        }
      } catch (_) {
        payable = isInspectionOnly ? 199.0 : 199.0;
      }

      try {
        const pastRes = await FixConnectApi.payments.getByBooking(bookingId);
        const past = pastRes?.data || [];
        const pastBox = document.getElementById('pastInvoicesContainer');
        if (pastBox) {
          pastBox.innerHTML = past.length
            ? past.map((p) => `
                <div class="p-3 rounded bg-light border mb-2">
                  <div class="d-flex justify-content-between mb-1 small">
                    <strong class="font-monospace">${esc(p.transaction_id)}</strong>
                    <span class="badge bg-success-subtle text-success">${esc(p.payment_status)}</span>
                  </div>
                  <div class="d-flex justify-content-between small">
                    <span>${esc(p.payment_method)}</span>
                    <strong>INR ${Number(p.amount).toFixed(2)}</strong>
                  </div>
                </div>
              `).join('')
            : '<div class="text-muted small">No recorded transactions yet for this booking.</div>';
        }
      } catch (_) {}
    }

    if (isInspectionOnly) {
      const rowRepair = document.getElementById('rowRepairAmount');
      if (rowRepair) rowRepair.style.display = 'none';
      document.getElementById('invoiceTitle').textContent = 'Inspection Fee Bill (Deferred Repair)';
    }
    document.getElementById('valRepair').textContent = `INR ${Math.max(0, payable - 199).toFixed(2)}`;
    document.getElementById('valTotalDue').textContent = `INR ${payable.toFixed(2)}`;

    if (auth.user) {
      document.getElementById('recCustomer').textContent = auth.profile?.name || auth.user.email || 'Customer';
    }

    payBtn.addEventListener('click', async () => {
      if (!bookingId) {
        FCUtils.showToast('No payable booking selected', 'warning');
        return;
      }
      const checked = document.querySelector('input[name="payMethod"]:checked');
      const rawMethod = (checked?.value || 'UPI').toUpperCase();
      const methodMap = { UPI: 'UPI_SIMULATION', CARD: 'CARD_SIMULATION', CASH: 'CASH' };
      const apiMethod = methodMap[rawMethod] || 'UPI_SIMULATION';

      payBtn.disabled = true;
      try {
        const res = await FixConnectApi.payments.pay(bookingId, apiMethod);
        const p = res?.data || {};
        document.getElementById('recTxn').textContent = p.transaction_id || 'TXN-LOCAL';
        document.getElementById('recBooking').textContent = p.booking_id || bookingId;
        document.getElementById('recMethod').textContent = p.payment_method || apiMethod;
        document.getElementById('recAmount').textContent = `INR ${Number(p.amount || payable).toFixed(2)}`;
        document.getElementById('payStatusBadge').className = 'badge bg-success text-white fw-bold';
        document.getElementById('payStatusBadge').textContent = 'STATUS: PAID';
        FCUtils.openModal('receiptModal');
      } catch (err) {
        FCUtils.showToast(err.message || 'Payment settlement failed', 'danger');
      } finally {
        payBtn.disabled = false;
      }
    });
  }

  // =========================================================================
  // 4. Complaints Page
  // =========================================================================
  async function loadCustomerComplaints() {
    const container = document.getElementById('complaintsListContainer');
    if (!container) return;

    try {
      const res = await FCAPI.get('/customer/complaints');
      const list = res?.data || [];
      if (!list.length) {
        container.innerHTML = '<div class="col-12"><div class="fc-card p-4 text-center text-muted">No support complaints filed yet.</div></div>';
        return;
      }
      container.innerHTML = list.map((c) => `
        <div class="col-12">
          <div class="fc-card p-4 shadow-sm border-start border-4 ${c.status === 'RESOLVED' ? 'border-success' : 'border-warning'}">
            <div class="d-flex justify-content-between align-items-center pb-2 mb-2 border-bottom flex-wrap gap-2">
              <div>
                <span class="badge ${c.status === 'RESOLVED' ? 'bg-success-subtle text-success' : 'bg-warning-subtle text-warning'} fw-bold">${esc(c.status)}</span>
                <h6 class="fw-bold text-dark mt-1 mb-0">${esc(c.category)}</h6>
                <span class="text-muted small">Case #${esc(c.id)} • Booking: <strong>${esc(c.booking_id)}</strong></span>
              </div>
              <span class="text-muted small">${esc((c.created_at || '').slice(0, 10))}</span>
            </div>
            <p class="small text-secondary mb-2">${esc(c.description)}</p>
            <div class="p-2 rounded bg-light small text-dark">${esc(c.admin_response || 'Pending operations SLA review')}</div>
          </div>
        </div>
      `).join('');
    } catch (err) {
      container.innerHTML = `<div class="col-12"><div class="alert alert-danger">${esc(err.message || 'Unable to load complaints')}</div></div>`;
    }
  }

  async function initComplaintsPage() {
    const form = document.getElementById('newComplaintForm');
    if (!form) return;
    const auth = await FixConnectApi.auth.requireAuth('CUSTOMER');
    if (!auth) return;

    try {
      const bRes = await FixConnectApi.customer.getBookings();
      const select = document.getElementById('compBooking');
      const bookings = bRes?.data || [];
      if (select && bookings.length) {
        select.innerHTML = '<option value="" disabled selected>-- Select your booking --</option>' +
          bookings.map((b) => `<option value="${esc(b.id)}">${esc(b.id)} (${esc(b.device_category)} - ${esc(b.technician_name || 'Partner')})</option>`).join('');
      }
    } catch (_) {}

    await loadCustomerComplaints();

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const payload = {
        booking_id: document.getElementById('compBooking')?.value,
        category: document.getElementById('compCategory')?.value,
        description: `${document.getElementById('compSubject')?.value.trim()}: ${document.getElementById('compDesc')?.value.trim()}`,
      };
      try {
        await FixConnectApi.complaints.create(payload);
        FCUtils.closeModal('fileComplaintModal');
        form.reset();
        FCUtils.showToast('Complaint submitted to Operations SLA queue', 'success');
        await loadCustomerComplaints();
      } catch (err) {
        FCUtils.showToast(err.message || 'Unable to file complaint', 'danger');
      }
    });
  }

  // =========================================================================
  // 5. Notifications Center
  // =========================================================================
  async function loadNotifications() {
    const container = document.getElementById('notifFullList');
    if (!container) return;

    try {
      const res = await FixConnectApi.notifications.getAll(false);
      const list = res?.data?.notifications || res?.data || [];
      if (!list.length) {
        container.innerHTML = '<div class="p-4 text-center text-muted">You have zero notifications right now.</div>';
        return;
      }
      container.innerHTML = list.map((n) => `
        <div class="p-4 border-bottom d-flex align-items-start gap-3 ${n.is_read ? 'bg-white' : 'bg-primary-subtle'}">
          <div class="rounded-circle ${n.is_read ? 'bg-light text-secondary' : 'bg-primary text-white'} d-flex align-items-center justify-content-center flex-shrink-0" style="width: 44px; height: 44px;">
            <i class="bi bi-bell-fill"></i>
          </div>
          <div class="flex-grow-1 min-w-0">
            <div class="d-flex justify-content-between mb-1">
              <h6 class="fw-bold text-dark mb-0">${esc(n.title)}</h6>
              <span class="text-muted small">${esc((n.created_at || '').slice(0, 16).replace('T', ' '))}</span>
            </div>
            <p class="text-secondary small mb-2">${esc(n.message)}</p>
            ${!n.is_read ? `<button type="button" class="btn btn-link btn-sm p-0 text-decoration-none" data-mark-read="${n.id}">Mark as read</button>` : ''}
          </div>
        </div>
      `).join('');
    } catch (err) {
      container.innerHTML = `<div class="p-4 text-center text-danger">${esc(err.message || 'Unable to load notifications')}</div>`;
    }
  }

  async function initNotificationsPage() {
    const container = document.getElementById('notifFullList');
    if (!container) return;
    const auth = await FixConnectApi.auth.requireAuth('CUSTOMER');
    if (!auth) return;

    await loadNotifications();

    document.getElementById('markAllNotifsBtn')?.addEventListener('click', async () => {
      await FixConnectApi.notifications.markAllRead();
      FCUtils.showToast('All notifications marked read', 'success');
      await loadNotifications();
    });

    container.addEventListener('click', async (event) => {
      const btn = event.target.closest('button[data-mark-read]');
      if (!btn) return;
      await FixConnectApi.notifications.markRead(btn.getAttribute('data-mark-read'));
      await loadNotifications();
    });
  }

  // =========================================================================
  // 6. Failure Handling
  // =========================================================================
  async function initFailureHandlingPage() {
    const box = document.getElementById('failureActionsGrid');
    if (!box) return;
    const auth = await FixConnectApi.auth.requireAuth('CUSTOMER');
    if (!auth) return;

    const { bookingId } = await resolveBookingId(['ACCEPTED', 'ON_THE_WAY', 'BOOKED', 'RUNNING_LATE']);
    document.getElementById('btnReportNoShow')?.addEventListener('click', async () => {
      if (!bookingId) return FCUtils.showToast('No active booking found', 'warning');
      try {
        await FixConnectApi.reliability.reportNoShow(bookingId, 'Technician failed to arrive during scheduled slot');
        FCUtils.showToast('No-show infraction recorded cleanly', 'success');
      } catch (err) {
        FCUtils.showToast(err.message || 'Report failed', 'danger');
      }
    });
    document.getElementById('btnCancelFree')?.addEventListener('click', async () => {
      if (!bookingId) return FCUtils.showToast('No active booking found', 'warning');
      try {
        await FixConnectApi.bookings.updateStatus(bookingId, 'CANCELLED', 'Cancelled by customer');
        FCUtils.showToast('Booking cancelled at INR 0 penalty', 'info');
        window.location.href = 'dashboard.html';
      } catch (err) {
        FCUtils.showToast(err.message || 'Cancellation failed', 'danger');
      }
    });
  }

  document.addEventListener('DOMContentLoaded', () => {
    initInspectionsPage();
    initEstimatesPage();
    initPaymentsPage();
    initComplaintsPage();
    initNotificationsPage();
    initFailureHandlingPage();
  });
})();
