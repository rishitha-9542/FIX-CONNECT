/**
 * FIXCONNECT - Cost Estimate & Quotation Decision Controller (frontend/js/estimates.js)
 * Manages itemized labor vs spare parts breakdown, 18% GST calculation,
 * and customer approval/deferral decisions.
 * STRICT ZERO EXTERNAL API DEPENDENCY.
 */

class EstimateController {
  constructor() {
    this.bookingId = this.getBookingId();
    this.estimateData = null;
    this.init();
  }

  getBookingId() {
    const params = new URLSearchParams(window.location.search);
    return params.get('id') || 'BK-8021';
  }

  async init() {
    await this.fetchEstimate();
    this.renderEstimateBreakdown();
    this.bindDecisionButtons();
  }

  async fetchEstimate() {
    try {
      if (window.FixConnectApi && window.FixConnectApi.estimates) {
        const res = await window.FixConnectApi.estimates.get(this.bookingId);
        this.estimateData = res.data || res;
      }
    } catch (e) {
      console.warn('[Estimates] Using default estimate data:', e.message);
      this.estimateData = {
        booking_id: this.bookingId,
        technician_name: 'Ravi Kumar',
        device: 'Samsung Front Load Washing Machine 8Kg',
        items: [
          { type: 'INSPECTION', name: 'Standard Doorstep Diagnostic Visit Fee', quantity: 1, unit_price: 199.0 },
          { type: 'SPARE_PART', name: 'Dual Solenoid Water Inlet Valve 220V (OEM Certified)', quantity: 1, unit_price: 1250.0 },
          { type: 'LABOR', name: 'Disassembly, Valve Replacement & Flow Calibration', quantity: 1, unit_price: 550.0 }
        ],
        subtotal: 1999.0,
        gst_percent: 18.0,
        gst_amount: 359.82,
        total_amount: 2358.82,
        warranty_days: 90,
        service_warranty_days: 30
      };
    }
  }

  renderEstimateBreakdown() {
    const tbody = document.getElementById('estimateItemsTable');
    if (!tbody || !this.estimateData.items) return;

    tbody.innerHTML = this.estimateData.items.map(item => `
      <tr>
        <td>
          <div class="fw-bold text-dark">${item.name}</div>
          <span class="badge ${item.type === 'SPARE_PART' ? 'bg-primary-subtle text-primary' : (item.type === 'LABOR' ? 'bg-teal-subtle text-teal' : 'bg-secondary-subtle text-secondary')} border small">
            ${item.type.replace('_', ' ')}
          </span>
        </td>
        <td class="text-center font-monospace">${item.quantity}</td>
        <td class="text-end font-monospace">₹${item.unit_price.toFixed(2)}</td>
        <td class="text-end fw-bold font-monospace">₹${(item.quantity * item.unit_price).toFixed(2)}</td>
      </tr>
    `).join('');

    const subtotalEl = document.getElementById('estimateSubtotal');
    if (subtotalEl) subtotalEl.textContent = `₹${this.estimateData.subtotal.toFixed(2)}`;

    const gstEl = document.getElementById('estimateGst');
    if (gstEl) gstEl.textContent = `₹${this.estimateData.gst_amount.toFixed(2)}`;

    const totalEl = document.getElementById('estimateTotal');
    if (totalEl) totalEl.textContent = `₹${this.estimateData.total_amount.toFixed(2)}`;
  }

  bindDecisionButtons() {
    const btnApprove = document.getElementById('btnApproveEstimate');
    if (btnApprove) {
      btnApprove.addEventListener('click', async () => {
        try {
          if (window.FixConnectApi && window.FixConnectApi.estimates) {
            await window.FixConnectApi.estimates.submitDecision(this.bookingId, 'APPROVED', 'Customer approved quotation');
          }
          if (window.FCUtils) {
            window.FCUtils.showToast('Estimate approved! Technician notified to proceed with repair.', 'success');
          }
          setTimeout(() => {
            window.location.href = `track-booking.html?id=${this.bookingId}`;
          }, 800);
        } catch (err) {
          alert('Failed to submit decision: ' + err.message);
        }
      });
    }

    const btnDefer = document.getElementById('btnDeferRepair');
    if (btnDefer) {
      btnDefer.addEventListener('click', async () => {
        if (confirm('Standard FixConnect Pricing Rule: You only pay the ₹199 doorstep inspection fee. The estimate remains locked for 30 days. Proceed?')) {
          try {
            if (window.FixConnectApi && window.FixConnectApi.estimates) {
              await window.FixConnectApi.estimates.submitDecision(this.bookingId, 'REPAIR_DEFERRED', 'Customer chose repair later');
            }
            if (window.FCUtils) {
              window.FCUtils.showToast('Repair deferred. Only ₹199 inspection fee payable.', 'info');
            }
            setTimeout(() => {
              window.location.href = `payments.html?id=${this.bookingId}&type=inspection_only`;
            }, 800);
          } catch (err) {
            alert('Notice: ' + err.message);
          }
        }
      });
    }
  }
}

document.addEventListener('DOMContentLoaded', () => {
  window.fcEstimate = new EstimateController();
});
