/**
 * FixConnect Branch Registry & Network KPI Controller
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

    async function apiFetch(path, options = {}) {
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

    function showBranchAlert(message, type = 'info') {
        const el = document.getElementById('branchAlert');
        if (!el) return;
        el.className = `alert alert-${type} mb-3`;
        el.textContent = message;
        el.style.display = 'block';
    }

    class BranchRegistryController {
        async loadOverview() {
            const ov = await apiFetch('/branches/analytics/overview');
            document.getElementById('kpiBranchesTotal').textContent = String(ov.total_branches ?? 0);
            document.getElementById('kpiActiveStaff').textContent = String(ov.total_active_staff ?? 0);
            document.getElementById('kpiAvgUtil').textContent = `${ov.average_active_utilization_pct ?? 0}%`;
            document.getElementById('kpiAtRisk').textContent = String(ov.at_risk_branches ?? 0);
        }

        async loadBranches() {
            const status = document.getElementById('selBranchFilterStatus')?.value || '';
            const qs = status ? `?status=${encodeURIComponent(status)}` : '';
            const data = await apiFetch(`/branches${qs}`);
            const rows = data?.branches || [];
            const tbody = document.getElementById('branchTableBody');
            if (!tbody) return;
            tbody.innerHTML = rows.map((b) => `
                <tr>
                    <td><strong>${escapeHtml(b.branch_code)}</strong></td>
                    <td>${escapeHtml(b.name)}<div class="small text-muted">${escapeHtml(b.branch_type)}</div></td>
                    <td>${escapeHtml(b.city)} (${escapeHtml(b.pincode)})</td>
                    <td><span class="badge bg-secondary">${escapeHtml(b.status)}</span></td>
                    <td>${escapeHtml(b.daily_bay_capacity)}</td>
                    <td class="d-flex gap-1">
                        ${b.status === 'ONBOARDING' ? `<button class="btn btn-outline-success btn-sm" data-activate="${escapeHtml(b.id)}">Activate</button>` : ''}
                        <button class="btn btn-outline-primary btn-sm" data-inspect="${escapeHtml(b.id)}">Capacity</button>
                    </td>
                </tr>
            `).join('') || '<tr><td colspan="6" class="text-muted">No branches registered.</td></tr>';

            tbody.querySelectorAll('[data-activate]').forEach((btn) => {
                btn.addEventListener('click', async () => {
                    const id = Number(btn.getAttribute('data-activate'));
                    try {
                        await apiFetch(`/branches/${id}/status`, { method: 'PATCH', body: JSON.stringify({ status: 'ACTIVE' }) });
                        await Promise.all([this.loadBranches(), this.loadOverview()]);
                        showBranchAlert(`Branch #${id} activated.`, 'success');
                    } catch (err) {
                        showBranchAlert(err.message, 'danger');
                    }
                });
            });

            tbody.querySelectorAll('[data-inspect]').forEach((btn) => {
                btn.addEventListener('click', () => {
                    const id = Number(btn.getAttribute('data-inspect'));
                    window.dispatchEvent(new CustomEvent('fixconnect:select-branch', { detail: { branchId: id } }));
                });
            });
        }

        bindEvents() {
            document.getElementById('selBranchFilterStatus')?.addEventListener('change', () => {
                this.loadBranches().catch((e) => showBranchAlert(e.message, 'danger'));
            });

            document.getElementById('branchCreateForm')?.addEventListener('submit', async (ev) => {
                ev.preventDefault();
                try {
                    const created = await apiFetch('/branches', {
                        method: 'POST',
                        body: JSON.stringify({
                            branch_code: document.getElementById('txtBranchCode').value,
                            branch_type: document.getElementById('selBranchType').value,
                            name: document.getElementById('txtBranchName').value,
                            city: document.getElementById('txtCity').value,
                            state_code: document.getElementById('txtStateCode').value,
                            pincode: document.getElementById('txtPincode').value,
                            gstin: document.getElementById('txtGstin').value,
                            latitude: Number(document.getElementById('numLat').value),
                            longitude: Number(document.getElementById('numLon').value),
                            daily_bay_capacity: Number(document.getElementById('numBays').value),
                        }),
                    });
                    ev.target.reset();
                    showBranchAlert(`Onboarded branch ${created.branch_code}.`, 'success');
                    await Promise.all([this.loadBranches(), this.loadOverview()]);
                } catch (err) {
                    showBranchAlert(err.message, 'danger');
                }
            });

            document.getElementById('btnNearestLookup')?.addEventListener('click', async () => {
                const pin = document.getElementById('txtLookupPin').value.trim();
                try {
                    const data = await apiFetch(`/branches/nearest?pincode=${encodeURIComponent(pin)}`);
                    const list = data?.branches || [];
                    document.getElementById('nearestResults').innerHTML = list.length
                        ? list.map((b) => `<div><strong>${escapeHtml(b.branch_code)}</strong> — ${escapeHtml(b.name)} (${escapeHtml(b.pincode)})</div>`).join('')
                        : 'No active branches match this PIN.';
                } catch (err) {
                    showBranchAlert(err.message, 'danger');
                }
            });
        }

        async init() {
            this.bindEvents();
            try {
                await Promise.all([this.loadOverview(), this.loadBranches()]);
            } catch (err) {
                showBranchAlert(err.message, 'danger');
            }
        }
    }

    if (typeof window !== 'undefined') {
        window.FixConnectBranchApi = { apiFetch, showBranchAlert, escapeHtml };
        document.addEventListener('DOMContentLoaded', () => {
            const ctrl = new BranchRegistryController();
            ctrl.init();
        });
    }
})();
