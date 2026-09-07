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
      console.warn('[Inspection] Using default diagnostic data:', e.message);
      this.inspectionData = {
        booking_id: this.bookingId,
        technician_name: 'Ravi Kumar',
        inspection_date: 'Today, 03:15 PM',
        device_category: 'Washing Machine',
        model_number: 'Samsung WW80T554DAX/TL (8.0 Kg Front Load)',
        reported_issue: 'Water not entering drum & error code 4C displayed',
        inspection_fee: 199.0,
        findings: 'Primary dual-solenoid intake valve coil is open-circuit (burnt coil). Minor limescale deposits in detergent dispensing manifold.',
        checklist: [
          { item: 'Power Supply & Grounding Continuity', result: 'PASSED', notes: '230V AC stable, ground resistance < 2 Ohms' },
          { item: 'Water Pressure at Inlet Tap', result: 'PASSED', notes: 'Normal household tap pressure ~1.8 bar' },
          { item: 'Inlet Solenoid Valve Coil Resistance', result: 'FAILED', notes: 'Coil A shows infinite resistance (open-circuit defect)' },
          { item: 'Drum Bearing & Spider Arm Assembly', result: 'PASSED', notes: 'Smooth manual rotation, zero radial play' },
          { item: 'Drain Pump & Impeller Cleanliness', result: 'PASSED', notes: 'Coin trap clean, impeller turns freely' }
        ],
        recommended_action: 'Replace Dual Solenoid Water Inlet Valve (Part #VAL-WM-SOL-220)'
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
