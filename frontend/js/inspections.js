/**
 * FIXCONNECT - Appliance Inspection & Diagnostics Controller (frontend/js/inspections.js)
 * Manages technician diagnostic checklist, component failure analysis, and inspection fee policy.
 * STRICT ZERO EXTERNAL API DEPENDENCY.
 */

class InspectionController {
  constructor() {
    this.bookingId = this.getBookingId();
    this.inspectionData = null;
    this.init();
  }

  getBookingId() {
    const params = new URLSearchParams(window.location.search);
    return params.get('id') || 'BK-8021';
  }

  async init() {
    await this.fetchInspection();
    this.renderInspectionSummary();
    this.renderDiagnosticChecklist();
    this.bindActions();
  }

  async fetchInspection() {
    try {
      if (window.FixConnectApi && window.FixConnectApi.inspections) {
        const res = await window.FixConnectApi.inspections.get(this.bookingId);
        this.inspectionData = res.data || res;
      }
    } catch (e) {
      console.error('[Inspection] Failed to load live inspection:', e.message);
      this.inspectionData = {
        booking_id: this.bookingId,
        technician_name: 'Assigned Technician',
        model_number: 'Awaiting live record',
        inspection_fee: 199.0,
        findings: 'Inspection report has not been submitted yet.',
        checklist: [],
      };
    }
  }

  renderInspectionSummary() {
    const techEl = document.getElementById('inspTechName');
    if (techEl) techEl.textContent = this.inspectionData.technician_name;

    const deviceEl = document.getElementById('inspDeviceModel');
    if (deviceEl) deviceEl.textContent = this.inspectionData.model_number;

    const findingsEl = document.getElementById('inspFindings');
    if (findingsEl) findingsEl.textContent = this.inspectionData.findings;

    const feeEl = document.getElementById('inspFeeBadge');
    if (feeEl) feeEl.textContent = `Inspection Fee: ₹${this.inspectionData.inspection_fee}`;
  }

  renderDiagnosticChecklist() {
    const tbody = document.getElementById('inspectionChecklistTable');
    if (!tbody || !this.inspectionData.checklist) return;

    tbody.innerHTML = this.inspectionData.checklist.map(row => {
      const isPass = row.result === 'PASSED';
      return `
        <tr>
          <td><strong class="text-dark">${row.item}</strong></td>
          <td>
            <span class="badge ${isPass ? 'bg-success-subtle text-success border-success-subtle' : 'bg-danger-subtle text-danger border-danger-subtle'} border px-2 py-1">
              <i class="bi ${isPass ? 'bi-check-circle-fill' : 'bi-x-circle-fill'} me-1"></i> ${row.result}
            </span>
          </td>
          <td class="small text-secondary">${row.notes}</td>
        </tr>
      `;
    }).join('');
  }

  bindActions() {
    const btnApprove = document.getElementById('btnProceedToEstimate');
    if (btnApprove) {
      btnApprove.addEventListener('click', () => {
        window.location.href = `estimates.html?id=${this.bookingId}`;
      });
    }

    const btnDefer = document.getElementById('btnRepairLater');
    if (btnDefer) {
      btnDefer.addEventListener('click', () => {
        if (confirm('Standard Rule: You pay only the ₹199 doorstep diagnostic inspection fee. You can reschedule the repair anytime within 30 days without re-paying inspection. Proceed?')) {
          if (window.FCUtils) {
            window.FCUtils.showToast('Repair deferred. Inspection fee ₹199 due at door.', 'info');
          }
          setTimeout(() => {
            window.location.href = `payments.html?id=${this.bookingId}&type=inspection_only`;
          }, 600);
        }
      });
    }
  }
}

document.addEventListener('DOMContentLoaded', () => {
  window.fcInspection = new InspectionController();
});
