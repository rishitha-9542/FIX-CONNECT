/**
 * FixConnect Admin B2B Facilities & Commercial Billing Controller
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

    class B2BConsoleController {
        showAlert(message, type = 'info') {
            const box = document.getElementById('b2bAlert');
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

        async loadOverview() {
            const ov = await this.apiFetch('/b2b/analytics/overview');
            document.getElementById('kpiB2bActive').textContent = String(ov.active_accounts ?? 0);
            document.getElementById('kpiB2bSites').textContent = String(ov.total_sites ?? 0);
            document.getElementById('kpiB2bOpenWos').textContent = String(ov.open_work_orders ?? 0);
            document.getElementById('kpiB2bBilled').textContent = `Rs ${ov.total_net_billed ?? 0}`;
            document.getElementById('kpiB2bAr').textContent = `Rs ${ov.total_ar_outstanding ?? 0}`;
        }

        async loadAccounts() {
            const data = await this.apiFetch('/b2b/accounts');
            const rows = data?.accounts || [];
            const tbody = document.getElementById('b2bAccountsBody');
            if (!tbody) return;
            tbody.innerHTML = rows.map((a) => `
                <tr>
                    <td><strong>${escapeHtml(a.account_code)}</strong></td>
                    <td>${escapeHtml(a.company_name)}</td>
                    <td>${escapeHtml(a.industry_sector)}</td>
                    <td>${escapeHtml(a.sla_tier)}</td>
                    <td>Rs ${escapeHtml(a.credit_limit)}</td>
                    <td><span class="badge bg-secondary">${escapeHtml(a.status)}</span></td>
                    <td><button class="btn btn-outline-primary btn-sm" data-acc-id="${escapeHtml(a.id)}">Select</button></td>
                </tr>
            `).join('') || '<tr><td colspan="7" class="text-muted">No enterprise accounts registered.</td></tr>';

            tbody.querySelectorAll('[data-acc-id]').forEach((btn) => {
                btn.addEventListener('click', async () => {
                    const id = Number(btn.getAttribute('data-acc-id'));
                    document.getElementById('numInvAccId').value = String(id);
                    await this.loadWorkOrders(id);
                });
            });
        }

        async loadWorkOrders(accountId = null) {
            const qs = accountId ? `?account_id=${accountId}` : '';
            const data = await this.apiFetch(`/b2b/work-orders${qs}`);
            const rows = data?.work_orders || [];
            const tbody = document.getElementById('b2bWoBody');
            if (!tbody) return;
            tbody.innerHTML = rows.map((w) => `
                <tr>
                    <td><strong>${escapeHtml(w.work_order_number)}</strong></td>
                    <td>${escapeHtml(w.work_type)}</td>
                    <td>${escapeHtml(w.priority)}</td>
                    <td><span class="badge bg-secondary">${escapeHtml(w.status)}</span></td>
                    <td>Rs ${escapeHtml((Number(w.labor_amount || 0) + Number(w.parts_amount || 0)).toFixed(2))}</td>
                    <td>${w.sla_breached ? 'BREACHED' : 'ON_TRACK'}</td>
                </tr>
            `).join('') || '<tr><td colspan="6" class="text-muted">No commercial work orders found.</td></tr>';
        }

        bindEvents() {
            document.getElementById('b2bAccountForm')?.addEventListener('submit', async (ev) => {
                ev.preventDefault();
                try {
                    const created = await this.apiFetch('/b2b/accounts', {
                        method: 'POST',
                        body: JSON.stringify({
                            account_code: document.getElementById('txtAccCode').value,
                            industry_sector: document.getElementById('selSector').value,
                            company_name: document.getElementById('txtCompanyName').value,
                            gstin: document.getElementById('txtAccGstin').value,
                            sla_tier: document.getElementById('selSlaTier').value,
                            billing_email: document.getElementById('txtBillingEmail').value,
                            credit_limit: document.getElementById('numCreditLimit').value,
                            billing_address: document.getElementById('txtBillingAddr').value,
                        }),
                    });
                    ev.target.reset();
                    this.showAlert(`Created B2B account ${created.account_code}.`, 'success');
                    await Promise.all([this.loadOverview(), this.loadAccounts()]);
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });

            document.getElementById('b2bConsolidateForm')?.addEventListener('submit', async (ev) => {
                ev.preventDefault();
                const accId = Number(document.getElementById('numInvAccId').value);
                try {
                    const inv = await this.apiFetch(`/b2b/accounts/${accId}/invoices/consolidate`, {
                        method: 'POST',
                        body: JSON.stringify({ billing_period: document.getElementById('txtInvPeriod').value }),
                    });
                    this.showAlert(`Generated ${inv.invoice_number} (Net Payable: Rs ${inv.net_payable}).`, 'success');
                    await Promise.all([this.loadOverview(), this.loadAccounts(), this.loadWorkOrders(accId)]);
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });

            document.getElementById('btnRunPmPlanner')?.addEventListener('click', async () => {
                try {
                    const res = await this.apiFetch('/b2b/jobs/auto-schedule-pm', { method: 'POST', body: '{}' });
                    this.showAlert(`PM Planner created ${res.created_work_orders_count} work orders.`, 'info');
                    await Promise.all([this.loadOverview(), this.loadWorkOrders()]);
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });

            document.getElementById('btnExportArCsv')?.addEventListener('click', () => {
                window.open(`${resolveApiBaseUrl()}/b2b/analytics/ar-aging.csv`, '_blank');
            });
        }

        async init() {
            this.bindEvents();
            try {
                await Promise.all([this.loadOverview(), this.loadAccounts(), this.loadWorkOrders()]);
            } catch (err) {
                this.showAlert(err.message, 'danger');
            }
        }
    }

    if (typeof document !== 'undefined') {
        document.addEventListener('DOMContentLoaded', () => {
            const ctrl = new B2BConsoleController();
            ctrl.init();
        });
    }
})();
