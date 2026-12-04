/**
 * Technician Active Job, Doorstep Inspection & Estimate Controller
 */

(function () {
  let currentBooking = null;

  async function loadActiveJob() {
    const auth = await FixConnectApi.auth.requireAuth('TECHNICIAN');
    if (!auth) return;

    const statusEl = document.getElementById('curStatusTxt');
    const refBadge = document.getElementById('activeJobRefBadge');

    try {
      const res = await FixConnectApi.technician.getActiveJob();
      currentBooking = res?.data || null;
      if (!currentBooking) {
        if (refBadge) refBadge.textContent = 'No Active Job';
        if (statusEl) statusEl.textContent = 'No active job assigned currently.';
        return;
      }

      if (refBadge) refBadge.textContent = `Job Reference: ${currentBooking.id}`;
      if (statusEl) statusEl.textContent = currentBooking.status;
      document.getElementById('actCustName').textContent = currentBooking.customer_name || 'Customer';
      document.getElementById('actCustPhone').textContent = currentBooking.customer_phone || 'N/A';
      document.getElementById('actCustAddress').textContent = currentBooking.customer_address || '';
      document.getElementById('actCustArea').textContent = currentBooking.customer_area || '';
      document.getElementById('actDeviceName').textContent = `${currentBooking.device_category || 'Appliance'} ${currentBooking.device_model || ''}`.trim();
      document.getElementById('actDeviceSymptom').textContent = currentBooking.problem_description || '';
    } catch (err) {
      if (statusEl) statusEl.textContent = err.message || 'Unable to load active job';
    }
  }

  async function advanceMilestone(status, label) {
    if (!currentBooking) {
      FCUtils.showToast('No active job loaded', 'warning');
      return;
    }
    try {
      await FixConnectApi.bookings.updateStatus(currentBooking.id, status, label);
      currentBooking.status = status;
      document.getElementById('curStatusTxt').textContent = label || status;
      FCUtils.showToast(`Booking ${currentBooking.id} updated to ${status}`, 'success');
    } catch (err) {
      FCUtils.showToast(err.message || 'Status update blocked by workflow guard', 'danger');
    }
  }

  async function submitInspectionAndEstimate(event) {
    event.preventDefault();
    if (!currentBooking) {
      FCUtils.showToast('No active job loaded', 'warning');
      return;
    }
    const partsCost = Number(document.getElementById('diagPartsCost').value || 0);
    const laborCost = Number(document.getElementById('diagLaborCost').value || 0);
    const problem = document.getElementById('diagProblem').value.trim();
    const cause = document.getElementById('diagCause').value.trim();
    const partsDesc = document.getElementById('diagPartsDesc').value.trim();
    const notes = document.getElementById('diagNotes').value.trim();

    try {
      await FixConnectApi.inspection.submit({
        booking_id: currentBooking.id,
        diagnosed_problem: problem,
        root_cause: cause,
        parts_required: partsDesc,
        notes,
      });
      await FixConnectApi.estimate.submit({
        booking_id: currentBooking.id,
        parts_cost: partsCost,
        labor_cost: laborCost,
        items: [{ item_name: partsDesc, item_type: 'PART', quantity: 1, unit_price: partsCost }],
        notes,
      });
      FCUtils.showToast('Inspection & itemized estimate saved and sent to customer!', 'success');
      await loadActiveJob();
    } catch (err) {
      FCUtils.showToast(err.message || 'Failed to submit inspection/estimate', 'danger');
    }
  }

  function updateEstimatePreview() {
    const p = Number(document.getElementById('diagPartsCost')?.value || 0);
    const l = Number(document.getElementById('diagLaborCost')?.value || 0);
    const totalEl = document.getElementById('calcEstimateTotal');
    if (totalEl) totalEl.textContent = `INR ${(p + l).toLocaleString('en-IN')}`;
  }

  document.addEventListener('DOMContentLoaded', () => {
    document.getElementById('diagPartsCost')?.addEventListener('input', updateEstimatePreview);
    document.getElementById('diagLaborCost')?.addEventListener('input', updateEstimatePreview);
    document.getElementById('techEstimateForm')?.addEventListener('submit', submitInspectionAndEstimate);
    document.querySelectorAll('button[data-milestone]').forEach((btn) => {
      btn.addEventListener('click', () => {
        advanceMilestone(btn.getAttribute('data-milestone'), btn.getAttribute('data-label'));
      });
    });
    loadActiveJob();
  });
})();
