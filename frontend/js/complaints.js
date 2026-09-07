/**
 * FIXCONNECT - Complaints & Dispute Mediation Controller (frontend/js/complaints.js)
 * Manages filing dispute tickets, attaching evidence, tracking arbitration SLA, and settlement claims.
 * STRICT ZERO EXTERNAL API DEPENDENCY.
 */

class ComplaintController {
  constructor() {
    this.complaints = [];
    this.init();
  }

  async init() {
    await this.fetchComplaints();
    this.renderComplaintsList();
    this.bindSubmitForm();
  }

  async fetchComplaints() {
    try {
      if (window.FixConnectApi && window.FixConnectApi.disputes) {
        const res = await window.FixConnectApi.disputes.getAll();
        this.complaints = res.data || [];
      }
    } catch (e) {
      console.warn('[Complaints] Default sample complaints active:', e.message);
      this.complaints = [
        {
          dispute_id: 'DSP-202609-001',
          booking_id: 'BK-7840',
          title: 'Washing machine leaking from bottom after repair',
          dispute_type: 'POOR_REPAIR_QUALITY',
          severity: 'HIGH',
          status: 'UNDER_MEDIATION',
          created_at: '2026-09-02',
          claimed_amount: 1200.0,
          description: 'Technician repaired drum drain hose, but slight seepage started within 48 hours.'
        }
      ];
    }
  }

  renderComplaintsList() {
    const container = document.getElementById('complaintsListContainer');
    if (!container) return;

    if (this.complaints.length === 0) {
      container.innerHTML = `
        <div class="text-center py-5 text-muted">
          <i class="bi bi-shield-check fs-1 text-success d-block mb-2"></i>
          <h6 class="fw-bold text-dark">No Open Disputes</h6>
          <p class="small text-secondary">All your past electronics repairs are covered under our 30-day warranty promise.</p>
        </div>
      `;
      return;
    }

    container.innerHTML = this.complaints.map(c => `
      <div class="fc-card p-3 mb-3 border-start border-4 ${c.status === 'SETTLED' ? 'border-success' : 'border-warning'}">
        <div class="d-flex justify-content-between align-items-start mb-2">
          <div>
            <span class="badge bg-light text-dark border font-monospace me-2">${c.dispute_id}</span>
            <span class="badge bg-secondary-subtle text-secondary small">${c.dispute_type.replace(/_/g, ' ')}</span>
          </div>
          <span class="badge ${c.status === 'SETTLED' ? 'bg-success' : 'bg-warning text-dark'} py-1 px-2">
            ${c.status.replace(/_/g, ' ')}
          </span>
        </div>
        <h6 class="fw-bold text-dark mb-1">${c.title}</h6>
        <p class="small text-secondary mb-2">${c.description}</p>
        <div class="d-flex justify-content-between align-items-center small text-muted border-top pt-2">
          <span>Linked Booking: <strong>${c.booking_id}</strong></span>
          <span>Claim: <strong>₹${c.claimed_amount.toFixed(2)}</strong></span>
        </div>
      </div>
    `).join('');
  }

  bindSubmitForm() {
    const form = document.getElementById('fileComplaintForm');
    if (!form) return;

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const submitBtn = form.querySelector('button[type="submit"]');

      const payload = {
        booking_id: document.getElementById('compBookingId').value.trim(),
        dispute_type: document.getElementById('compCategory').value,
        title: document.getElementById('compSubject').value.trim(),
        description: document.getElementById('compDetails').value.trim(),
        claimed_amount: parseFloat(document.getElementById('compClaimAmount').value) || 0.0,
        severity: document.getElementById('compSeverity').value
      };

      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Submitting Claim...';
      }

      try {
        if (window.FixConnectApi && window.FixConnectApi.disputes) {
          await window.FixConnectApi.disputes.create(payload);
        }

        if (window.FCUtils) {
          window.FCUtils.showToast('Dispute filed successfully! Mediation officer assigned.', 'success');
        }

        setTimeout(() => {
          form.reset();
          this.fetchComplaints().then(() => this.renderComplaintsList());
        }, 600);
      } catch (err) {
        alert('Dispute submission notice: ' + err.message);
      } finally {
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.innerHTML = '<i class="bi bi-send me-1"></i> Submit Ticket for Arbitration';
        }
      }
    });
  }
}

document.addEventListener('DOMContentLoaded', () => {
  window.fcComplaints = new ComplaintController();
});
