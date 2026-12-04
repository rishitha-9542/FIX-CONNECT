/**
 * FixConnect Customer AMC Portal Controller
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

    class CustomerAMCPortal {
        showAlert(message, type = 'info') {
            const box = document.getElementById('amcAlert');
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

        async loadPlans() {
            const data = await this.apiFetch('/amc/plans');
            const plans = data?.plans || [];
            const grid = document.getElementById('planCardsGrid');
            const select = document.getElementById('selPlanId');

            if (select) {
                select.innerHTML = plans.map((p) => `<option value="${escapeHtml(p.id)}">${escapeHtml(p.name)} (${escapeHtml(p.tier)})</option>`).join('');
            }
            if (grid) {
                grid.innerHTML = plans.length
                    ? plans.map((p) => `
                        <div class="plan-tile">
                            <div class="d-flex justify-content-between align-items-center mb-1">
                                <strong>${escapeHtml(p.name)}</strong>
                                <span class="badge bg-primary">${escapeHtml(p.tier)}</span>
                            </div>
                            <div class="small text-muted mb-2">${escapeHtml(p.device_category)} • ${escapeHtml(p.duration_months)}m • ${escapeHtml(p.visit_frequency)}</div>
                            <div class="h5 fw-bold mb-1">Rs ${escapeHtml(p.base_price)} <span class="small text-muted fw-normal">+ ${escapeHtml(p.gst_rate_pct)}% GST</span></div>
                            <div class="small">${escapeHtml(p.included_visits)} Preventive Visits • ${escapeHtml(p.parts_discount_pct)}% Parts Off • ${escapeHtml(p.priority_sla_hours)}h SLA</div>
                        </div>
                    `).join('')
                    : '<div class="text-muted small">No active AMC plans published yet.</div>';
            }
        }

        async loadSubscriptions() {
            const data = await this.apiFetch('/amc/subscriptions/my');
            const subs = data?.subscriptions || [];
            const container = document.getElementById('mySubscriptionsList');
            if (!container) return;

            container.innerHTML = subs.length
                ? subs.map((s) => `
                    <div class="border rounded p-3 mb-3">
                        <div class="d-flex justify-content-between align-items-start flex-wrap gap-2">
                            <div>
                                <strong>${escapeHtml(s.contract_number)}</strong> — ${escapeHtml(s.appliance_label)} (${escapeHtml(s.appliance_serial)})
                                <div class="small text-muted">${escapeHtml(s.start_date)} to ${escapeHtml(s.end_date)} | Visits Remaining: ${escapeHtml(s.visits_remaining)}/${escapeHtml(s.visits_total)}</div>
                            </div>
                            <div class="d-flex gap-2 align-items-center">
                                <span class="badge bg-secondary">${escapeHtml(s.status)}</span>
                                ${s.status === 'ACTIVE' ? `<button class="btn btn-outline-success btn-sm" data-renew="${escapeHtml(s.id)}">Renew</button>` : ''}
                                ${s.status === 'ACTIVE' ? `<button class="btn btn-outline-danger btn-sm" data-cancel="${escapeHtml(s.id)}">Cancel</button>` : ''}
                            </div>
                        </div>
                        <div class="mt-2 small">
                            <strong>Scheduled Visits:</strong>
                            ${(s.visits || []).map((v) => `
                                <span class="badge bg-light text-dark border me-1">
                                    #${escapeHtml(v.visit_sequence)} ${escapeHtml(v.scheduled_date)} (${escapeHtml(v.status)})
                                </span>
                            `).join('')}
                        </div>
                    </div>
                `).join('')
                : '<div class="text-muted small">You do not have any AMC contracts yet.</div>';

            container.querySelectorAll('[data-renew]').forEach((btn) => {
                btn.addEventListener('click', async () => {
                    const id = Number(btn.getAttribute('data-renew'));
                    try {
                        const res = await this.apiFetch(`/amc/subscriptions/${id}/renew`, { method: 'POST', body: '{}' });
                        await this.loadSubscriptions();
                        this.showAlert(`Contract renewed (${res.zero_lapse_loyalty_applied ? '5% zero-lapse discount applied' : 'standard'}).`, 'success');
                    } catch (err) {
                        this.showAlert(err.message, 'danger');
                    }
                });
            });

            container.querySelectorAll('[data-cancel]').forEach((btn) => {
                btn.addEventListener('click', async () => {
                    const id = Number(btn.getAttribute('data-cancel'));
                    try {
                        const res = await this.apiFetch(`/amc/subscriptions/${id}/cancel`, {
                            method: 'POST',
                            body: JSON.stringify({ reason: 'Customer portal cancellation request' }),
                        });
                        await this.loadSubscriptions();
                        this.showAlert(`Cancelled. Prorated refund: Rs ${res.refund_breakdown?.total_refund ?? 0}`, 'warning');
                    } catch (err) {
                        this.showAlert(err.message, 'danger');
                    }
                });
            });
        }

        bindEvents() {
            document.getElementById('btnQuoteAmc')?.addEventListener('click', async () => {
                const planId = document.getElementById('selPlanId').value;
                if (!planId) return;
                try {
                    const res = await this.apiFetch(`/amc/plans/${planId}/quote`, {
                        method: 'POST',
                        body: JSON.stringify({ unit_count: Number(document.getElementById('numUnits').value || 1) }),
                    });
                    const q = res.quote;
                    const box = document.getElementById('amcQuotePreview');
                    box.style.display = 'block';
                    box.textContent =
                        `Taxable: Rs ${q.taxable_amount} | Multi-Unit Discount: Rs ${q.multi_unit_discount} | ` +
                        `CGST: Rs ${q.cgst_amount} | SGST: Rs ${q.sgst_amount} | Total Payable: Rs ${q.total_payable}`;
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });

            document.getElementById('amcSubscribeForm')?.addEventListener('submit', async (ev) => {
                ev.preventDefault();
                try {
                    const res = await this.apiFetch('/amc/subscriptions', {
                        method: 'POST',
                        body: JSON.stringify({
                            plan_id: Number(document.getElementById('selPlanId').value),
                            appliance_label: document.getElementById('txtApplianceLabel').value,
                            appliance_serial: document.getElementById('txtApplianceSerial').value,
                            unit_count: Number(document.getElementById('numUnits').value || 1),
                            pincode: document.getElementById('txtAmcPincode').value,
                            service_address: document.getElementById('txtServiceAddress').value,
                        }),
                    });
                    ev.target.reset();
                    this.showAlert(`Activated ${res.subscription.contract_number}.`, 'success');
                    await this.loadSubscriptions();
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });
        }

        async init() {
            this.bindEvents();
            try {
                await Promise.all([this.loadPlans(), this.loadSubscriptions()]);
            } catch (err) {
                this.showAlert(err.message, 'danger');
            }
        }
    }

    if (typeof document !== 'undefined') {
        document.addEventListener('DOMContentLoaded', () => {
            const portal = new CustomerAMCPortal();
            portal.init();
        });
    }
})();
