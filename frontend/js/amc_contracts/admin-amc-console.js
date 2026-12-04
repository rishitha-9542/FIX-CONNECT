/**
 * FixConnect Admin AMC Plans & Revenue Schedule Controller
 */
(function () {
    'use strict';

    function resolveApiBaseUrl() {
        if (typeof window === 'undefined') return 'http://127.0.0.1:5000/api';
        const origin = window.location.origin;
        if (!origin || origin === 'null' || window.location.protocol === 'file:') {
            return 'http://127.0.0.1:5000/api';
        }
        return `${origin}/api`;
    }

    function escapeHtml(value) {
        return String(value ?? '')
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    function authHeaders() {
        const token = typeof sessionStorage !== 'undefined'
            ? sessionStorage.getItem('fixconnect_access_token')
            : null;
        return {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
        };
    }

    class AdminAMCConsole {
        showAlert(message, type = 'info') {
            const box = document.getElementById('adminAmcAlert');
            if (!box) return;
            box.className = `alert alert-${type} mb-3`;
            box.textContent = message;
            box.style.display = 'block';
        }

        async apiFetch(path, options = {}) {
            const resp = await fetch(`${resolveApiBaseUrl()}${path}`, {
                ...options,
                headers: { ...authHeaders(), ...(options.headers || {}) },
            });
            const json = await resp.json().catch(() => ({}));
            if (!resp.ok || json.success === false) {
                throw new Error(json.message || `HTTP ${resp.status}`);
            }
            return json.data;
        }

        async loadRevenueKpis() {
            const data = await this.apiFetch('/amc/analytics/revenue-schedule');
            const s = data?.summary || {};
            document.getElementById('kpiAmcActive').textContent = String(s.active_contracts ?? 0);
            document.getElementById('kpiAmcEarned').textContent = `Rs ${s.total_earned_revenue ?? 0}`;
            document.getElementById('kpiAmcDeferred').textContent = `Rs ${s.total_unearned_deferred_revenue ?? 0}`;
            document.getElementById('kpiAmcExpiring').textContent = String(s.expiring_within_30_days ?? 0);
        }

        async loadSubscriptions() {
            const data = await this.apiFetch('/amc/subscriptions');
            const subs = data?.subscriptions || [];
            const container = document.getElementById('adminSubsTableContainer');
            if (!container) return;
            container.innerHTML = subs.length
                ? `<table class="table table-sm align-middle">
                    <thead><tr><th>Contract</th><th>Customer</th><th>Plan</th><th>Term</th><th>Remaining</th><th>Status</th><th>Action</th></tr></thead>
                    <tbody>
                        ${subs.map((s) => {
                            const nextUpcoming = (s.visits || []).find((v) => v.status === 'UPCOMING' || v.status === 'BOOKED');
                            return `<tr>
                                <td><strong>${escapeHtml(s.contract_number)}</strong><div class="small text-muted">${escapeHtml(s.appliance_label)}</div></td>
                                <td>${escapeHtml(s.customer_name || s.customer_id)}</td>
                                <td>${escapeHtml(s.plan?.plan_code || s.plan_id)}</td>
                                <td>${escapeHtml(s.start_date)} -> ${escapeHtml(s.end_date)}</td>
                                <td>${escapeHtml(s.visits_remaining)}/${escapeHtml(s.visits_total)}</td>
                                <td><span class="badge bg-secondary">${escapeHtml(s.status)}</span></td>
                                <td>${nextUpcoming ? `<button class="btn btn-outline-success btn-sm" data-complete-sub="${escapeHtml(s.id)}" data-complete-visit="${escapeHtml(nextUpcoming.id)}">Complete Visit #${escapeHtml(nextUpcoming.visit_sequence)}</button>` : 'All visits settled'}</td>
                            </tr>`;
                        }).join('')}
                    </tbody>
                </table>`
                : '<div class="text-muted small">No AMC subscriptions found.</div>';

            container.querySelectorAll('[data-complete-visit]').forEach((btn) => {
                btn.addEventListener('click', async () => {
                    const subId = Number(btn.getAttribute('data-complete-sub'));
                    const visitId = Number(btn.getAttribute('data-complete-visit'));
                    try {
                        await this.apiFetch(`/amc/subscriptions/${subId}/visits/${visitId}/complete`, {
                            method: 'POST',
                            body: JSON.stringify({ inspection_notes: 'Completed via Admin Console' }),
                        });
                        await Promise.all([this.loadSubscriptions(), this.loadRevenueKpis()]);
                        this.showAlert('Preventive visit marked completed.', 'success');
                    } catch (err) {
                        this.showAlert(err.message, 'danger');
                    }
                });
            });
        }

        bindEvents() {
            document.getElementById('adminPlanCreateForm')?.addEventListener('submit', async (ev) => {
                ev.preventDefault();
                try {
                    const created = await this.apiFetch('/amc/plans', {
                        method: 'POST',
                        body: JSON.stringify({
                            plan_code: document.getElementById('txtPlanCode').value,
                            name: document.getElementById('txtPlanName').value,
                            tier: document.getElementById('selPlanTier').value,
                            device_category: document.getElementById('txtPlanDeviceCat').value,
                            duration_months: Number(document.getElementById('selPlanDuration').value),
                            visit_frequency: document.getElementById('selPlanFreq').value,
                            included_visits: Number(document.getElementById('numPlanVisits').value),
                            base_price: document.getElementById('numPlanPrice').value,
                            parts_discount_pct: document.getElementById('numPartsDisc').value,
                            priority_sla_hours: Number(document.getElementById('numSlaHours').value),
                        }),
                    });
                    ev.target.reset();
                    this.showAlert(`Published AMC plan ${created.plan_code}.`, 'success');
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });

            document.getElementById('btnSweepExpirations')?.addEventListener('click', async () => {
                try {
                    const summary = await this.apiFetch('/amc/jobs/sweep-expirations', { method: 'POST', body: '{}' });
                    await Promise.all([this.loadSubscriptions(), this.loadRevenueKpis()]);
                    this.showAlert(`Sweep completed: expired ${summary.expired_count} contracts, marked ${summary.missed_visits_marked} missed visits.`, 'info');
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });
        }

        async init() {
            this.bindEvents();
            try {
                await Promise.all([this.loadRevenueKpis(), this.loadSubscriptions()]);
            } catch (err) {
                this.showAlert(err.message, 'danger');
            }
        }
    }

    if (typeof document !== 'undefined') {
        document.addEventListener('DOMContentLoaded', () => {
            const consoleCtrl = new AdminAMCConsole();
            consoleCtrl.init();
        });
    }
})();
