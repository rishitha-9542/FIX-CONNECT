/**
 * FixConnect Franchise Royalty Settlement & CSV Export Controller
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

    class RoyaltySettlementController {
        showAlert(message, type = 'info') {
            const box = document.getElementById('royaltyAlert');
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

        async loadBranchOptions() {
            const data = await this.apiFetch('/branches');
            const sel = document.getElementById('selSettleBranch');
            if (!sel) return;
            const list = data?.branches || [];
            sel.innerHTML = list.map((b) => `<option value="${escapeHtml(b.id)}">${escapeHtml(b.branch_code)} — ${escapeHtml(b.name)}</option>`).join('');
        }

        async loadSettlements() {
            const data = await this.apiFetch('/branches/settlements');
            const rows = data?.settlements || [];
            const tbody = document.getElementById('settlementTableBody');
            if (!tbody) return;
            tbody.innerHTML = rows.map((s) => `
                <tr>
                    <td><strong>${escapeHtml(s.settlement_code)}</strong></td>
                    <td>${escapeHtml(s.branch_code || s.branch_id)}</td>
                    <td>${escapeHtml(s.period_month)}</td>
                    <td>Rs ${escapeHtml(s.commissionable_revenue)}</td>
                    <td>Rs ${escapeHtml((Number(s.royalty_fee || 0) + Number(s.marketing_fee || 0)).toFixed(2))}</td>
                    <td>Rs ${escapeHtml((Number(s.gst_on_fees || 0) + Number(s.tds_withheld || 0)).toFixed(2))}</td>
                    <td><strong>Rs ${escapeHtml(s.net_franchise_remittance)}</strong></td>
                    <td><span class="badge bg-secondary">${escapeHtml(s.status)}</span></td>
                    <td class="d-flex gap-1">
                        ${s.status === 'DRAFT' ? `<button class="btn btn-outline-primary btn-sm" data-approve="${escapeHtml(s.id)}">Approve</button>` : ''}
                        ${s.status === 'APPROVED' ? `<button class="btn btn-outline-success btn-sm" data-settle="${escapeHtml(s.id)}">Settle UTR</button>` : ''}
                    </td>
                </tr>
            `).join('') || '<tr><td colspan="9" class="text-muted">No royalty settlements created yet.</td></tr>';

            tbody.querySelectorAll('[data-approve]').forEach((btn) => {
                btn.addEventListener('click', async () => {
                    const id = Number(btn.getAttribute('data-approve'));
                    try {
                        await this.apiFetch(`/branches/settlements/${id}/approve`, { method: 'POST', body: '{}' });
                        await this.loadSettlements();
                        this.showAlert(`Settlement #${id} approved.`, 'success');
                    } catch (err) {
                        this.showAlert(err.message, 'danger');
                    }
                });
            });

            tbody.querySelectorAll('[data-settle]').forEach((btn) => {
                btn.addEventListener('click', async () => {
                    const id = Number(btn.getAttribute('data-settle'));
                    try {
                        await this.apiFetch(`/branches/settlements/${id}/settle`, {
                            method: 'POST',
                            body: JSON.stringify({ utr_reference: `UTR-${Date.now()}` }),
                        });
                        await this.loadSettlements();
                        this.showAlert(`Settlement #${id} settled.`, 'success');
                    } catch (err) {
                        this.showAlert(err.message, 'danger');
                    }
                });
            });
        }

        bindEvents() {
            document.getElementById('btnPreviewRoyalty')?.addEventListener('click', async () => {
                const branchId = document.getElementById('selSettleBranch').value;
                if (!branchId) return;
                try {
                    const p = await this.apiFetch(`/branches/${branchId}/royalties/preview`, {
                        method: 'POST',
                        body: JSON.stringify({
                            gross_revenue: document.getElementById('numGrossRevenue').value,
                            parts_passthrough: document.getElementById('numPartsPassthrough').value,
                        }),
                    });
                    const box = document.getElementById('royaltyPreviewBox');
                    box.style.display = 'block';
                    box.textContent =
                        `Commissionable: Rs ${p.commissionable_revenue} | Royalty: Rs ${p.royalty_fee} | ` +
                        `Marketing: Rs ${p.marketing_fee} | GST(18%): Rs ${p.gst_on_fees} | ` +
                        `TDS: Rs ${p.tds_withheld} | Net Remittance: Rs ${p.net_franchise_remittance}`;
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });

            document.getElementById('settlementCreateForm')?.addEventListener('submit', async (ev) => {
                ev.preventDefault();
                const branchId = document.getElementById('selSettleBranch').value;
                try {
                    const created = await this.apiFetch(`/branches/${branchId}/settlements`, {
                        method: 'POST',
                        body: JSON.stringify({
                            period_month: document.getElementById('txtPeriodMonth').value,
                            gross_revenue: document.getElementById('numGrossRevenue').value,
                            parts_passthrough: document.getElementById('numPartsPassthrough').value,
                        }),
                    });
                    this.showAlert(`Created draft ${created.settlement_code}.`, 'success');
                    await this.loadSettlements();
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });

            document.getElementById('btnExportRoyaltyCsv')?.addEventListener('click', () => {
                window.open(`${resolveApiBaseUrl()}/branches/analytics/royalties.csv`, '_blank');
            });
        }

        async init() {
            this.bindEvents();
            try {
                await Promise.all([this.loadBranchOptions(), this.loadSettlements()]);
            } catch (err) {
                this.showAlert(err.message, 'danger');
            }
        }
    }

    if (typeof document !== 'undefined') {
        document.addEventListener('DOMContentLoaded', () => {
            const ctrl = new RoyaltySettlementController();
            ctrl.init();
        });
    }
})();
