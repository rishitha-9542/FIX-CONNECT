/**
 * FixConnect Branch Capacity Window & Escalation Transfer Controller
 */
(function () {
    'use strict';

    class BranchCapacityController {
        constructor() {
            this.selectedBranchId = null;
        }

        get helpers() {
            return window.FixConnectBranchApi;
        }

        async loadBranchDetail(branchId) {
            this.selectedBranchId = branchId;
            const detail = await this.helpers.apiFetch(`/branches/${branchId}`);
            document.getElementById('capacitySection').style.display = 'block';
            document.getElementById('selectedBranchTitle').textContent = `${detail.branch_code} (${detail.name})`;
            const healthEl = document.getElementById('selectedBranchHealth');
            healthEl.textContent = detail.scorecard?.sla_health || 'UNKNOWN';

            const forecast = detail.forecast_7d;
            const fcEl = document.getElementById('forecastContainer');
            if (forecast?.days?.length) {
                fcEl.innerHTML = `<strong>7-Day Utilization:</strong> ${this.helpers.escapeHtml(forecast.utilization_pct)}% ` +
                    `(${this.helpers.escapeHtml(forecast.reserved_bays)} / ${this.helpers.escapeHtml(forecast.total_bays)} bays reserved)` +
                    '<div class="mt-2 d-flex flex-wrap gap-2">' +
                    forecast.days.map((d) => `<span class="badge bg-light text-dark border">${this.helpers.escapeHtml(d.window_date)}: ${this.helpers.escapeHtml(d.available_bays)} free</span>`).join('') +
                    '</div>';
            }
        }

        bindEvents() {
            window.addEventListener('fixconnect:select-branch', (ev) => {
                const branchId = ev.detail?.branchId;
                if (branchId) {
                    this.loadBranchDetail(branchId).catch((e) => this.helpers.showBranchAlert(e.message, 'danger'));
                }
            });

            document.getElementById('capacityForm')?.addEventListener('submit', async (ev) => {
                ev.preventDefault();
                if (!this.selectedBranchId) return;
                try {
                    await this.helpers.apiFetch(`/branches/${this.selectedBranchId}/capacity`, {
                        method: 'PUT',
                        body: JSON.stringify({
                            window_date: document.getElementById('txtCapDate').value,
                            slot_name: document.getElementById('selCapSlot').value,
                            total_bays: Number(document.getElementById('numCapTotal').value),
                            blocked_bays: Number(document.getElementById('numCapBlocked').value),
                        }),
                    });
                    await this.loadBranchDetail(this.selectedBranchId);
                    this.helpers.showBranchAlert('Capacity window updated.', 'success');
                } catch (err) {
                    this.helpers.showBranchAlert(err.message, 'danger');
                }
            });

            document.getElementById('escalationForm')?.addEventListener('submit', async (ev) => {
                ev.preventDefault();
                if (!this.selectedBranchId) return;
                try {
                    const esc = await this.helpers.apiFetch('/branches/escalations', {
                        method: 'POST',
                        body: JSON.stringify({
                            booking_id: document.getElementById('txtEscBooking').value,
                            from_branch_id: this.selectedBranchId,
                            to_branch_id: Number(document.getElementById('numEscToBranch').value),
                            reason: document.getElementById('txtEscReason').value,
                            priority: 'HIGH',
                        }),
                    });
                    ev.target.reset();
                    await this.loadBranchDetail(this.selectedBranchId);
                    this.helpers.showBranchAlert(`Escalation #${esc.id} created (${esc.status}).`, 'warning');
                } catch (err) {
                    this.helpers.showBranchAlert(err.message, 'danger');
                }
            });
        }
    }

    if (typeof document !== 'undefined') {
        document.addEventListener('DOMContentLoaded', () => {
            const ctrl = new BranchCapacityController();
            ctrl.bindEvents();
        });
    }
})();
