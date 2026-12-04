/**
 * FixConnect - Multi-Party Escrow Payment Vault & Double-Entry Ledger Controller
 * Connects escrow-vault.html to /api/payments/escrow/... backend endpoints.
 * Strictly removes client-side hardcoded OTP bypasses.
 */

(function () {
    'use strict';

    function resolveApiBaseUrl() {
        if (typeof window === 'undefined') return 'http://127.0.0.1:5000/api';
        const origin = window.location.origin;
        if (!origin || origin === 'null' || window.location.protocol === 'file:') {
            return 'http://127.0.0.1:5000/api';
        }
        if (origin.includes('localhost') || origin.includes('127.0.0.1')) {
            return `${origin}/api`;
        }
        return '/api';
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
        const token = (typeof sessionStorage !== 'undefined')
            ? sessionStorage.getItem('fixconnect_access_token')
            : null;
        return {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            ...(token ? { 'Authorization': `Bearer ${token}` } : {})
        };
    }

    class EscrowVaultViewerController {
        constructor() {
            this.apiBase = resolveApiBaseUrl();
            this.vaults = [];
            this.selectedVault = null;
            this.init();
        }

        async init() {
            this.bindEvents();
            await this.refreshAll();
        }

        bindEvents() {
            const btnInit = document.getElementById('btnInitiateEscrow');
            if (btnInit) btnInit.addEventListener('click', () => this.initiateEscrow());

            const btnRelease = document.getElementById('btnReleaseEscrowOtp');
            if (btnRelease) btnRelease.addEventListener('click', () => this.releaseEscrow());

            const btnDispute = document.getElementById('btnRaiseDisputeHold');
            if (btnDispute) btnDispute.addEventListener('click', () => this.toggleDisputeHold());

            const btnRefund = document.getElementById('btnRefundEscrow');
            if (btnRefund) btnRefund.addEventListener('click', () => this.refundEscrow());
        }

        showAlert(message, type = 'success') {
            const box = document.getElementById('escrowActionAlert');
            if (!box) return;
            box.style.display = 'block';
            box.className = `alert alert-${type} mb-4`;
            box.textContent = message;
        }

        async refreshAll() {
            await Promise.all([this.loadVaults(), this.loadLedger()]);
        }

        async loadVaults() {
            const tbody = document.getElementById('escrowVaultsTableBody');
            try {
                const resp = await fetch(`${this.apiBase}/payments/escrow/vaults`, {
                    headers: authHeaders(),
                    credentials: 'include'
                });
                const payload = await resp.json();
                if (!resp.ok || !payload.data) throw new Error(payload.message || `HTTP ${resp.status}`);

                this.vaults = payload.data.vaults || [];
                const tb = payload.data.trial_balance;
                const pill = document.getElementById('escrowLedgerBalancePill');
                if (pill && tb) {
                    pill.className = `badge px-3 py-2 ${tb.is_balanced ? 'bg-success' : 'bg-danger'}`;
                    pill.textContent = tb.is_balanced
                        ? `● COA Balanced (${tb.total_entries_count} entries)`
                        : `⚠️ Ledger Imbalance (${tb.trial_balance_net_diff})`;
                }

                this.renderVaultsTable();
                if (this.selectedVault) {
                    const updated = this.vaults.find(v => v.booking_id === this.selectedVault.booking_id);
                    this.selectVault(updated || this.vaults[0] || null);
                } else if (this.vaults.length) {
                    this.selectVault(this.vaults[0]);
                } else {
                    this.selectVault(null);
                }
            } catch (err) {
                if (tbody) {
                    tbody.innerHTML = `<tr><td colspan="7" class="text-center text-danger py-3">Failed to load vaults: ${escapeHtml(err.message)}</td></tr>`;
                }
            }
        }

        renderVaultsTable() {
            const tbody = document.getElementById('escrowVaultsTableBody');
            if (!tbody) return;
            if (!this.vaults.length) {
                tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted py-3">No escrow vaults locked yet.</td></tr>';
                return;
            }
            tbody.innerHTML = '';
            this.vaults.forEach(v => {
                const tr = document.createElement('tr');
                tr.innerHTML = `
                    <td class="fw-bold font-monospace">${escapeHtml(v.booking_id)}</td>
                    <td>₹${Number(v.gross_amount || 0).toFixed(2)}</td>
                    <td class="text-success fw-semibold">₹${Number(v.technician_net_payable || 0).toFixed(2)}</td>
                    <td>₹${Number(v.tds_194c_withheld || 0).toFixed(2)}</td>
                    <td><span class="badge bg-light text-dark border">${escapeHtml(v.escrow_status)}</span></td>
                    <td>${v.dispute_hold ? '<span class="badge bg-danger">HOLD</span>' : '<span class="text-muted">None</span>'}</td>
                    <td><button class="btn btn-sm btn-outline-primary" data-booking="${escapeHtml(v.booking_id)}">Inspect</button></td>
                `;
                tr.querySelector('button').addEventListener('click', () => this.selectVault(v));
                tbody.appendChild(tr);
            });
        }

        selectVault(vault) {
            this.selectedVault = vault;
            const title = document.getElementById('lblSelectedVaultTitle');
            const meta = document.getElementById('lblSelectedVaultMeta');
            const badge = document.getElementById('escrowVaultStatusBadge');
            const grossEl = document.getElementById('lblEscrowGrossAmount');
            const baseEl = document.getElementById('lblEscrowTaxableBase');
            const gstEl = document.getElementById('lblEscrowGstCollected');
            const feeEl = document.getElementById('lblEscrowPlatformFee');
            const netEl = document.getElementById('lblEscrowTechNet');

            const btnRelease = document.getElementById('btnReleaseEscrowOtp');
            const btnDispute = document.getElementById('btnRaiseDisputeHold');
            const btnRefund = document.getElementById('btnRefundEscrow');

            if (!vault) {
                if (title) title.textContent = 'No Escrow Vault Selected';
                if (meta) meta.textContent = 'Lock funds above or select an existing escrow vault.';
                if (badge) { badge.className = 'badge bg-secondary fs-6 px-3 py-2'; badge.textContent = 'NONE SELECTED'; }
                [grossEl, baseEl, gstEl, feeEl, netEl].forEach(el => { if (el) el.textContent = '₹0.00'; });
                [btnRelease, btnDispute, btnRefund].forEach(b => { if (b) b.disabled = true; });
                return;
            }

            if (title) title.textContent = `Booking #${vault.booking_id} Escrow Ledger`;
            if (meta) meta.textContent = `Customer #${vault.customer_id} | Technician #${vault.technician_id} | Method: ${vault.payment_method}`;
            if (grossEl) grossEl.textContent = `₹${Number(vault.gross_amount || 0).toFixed(2)}`;
            if (baseEl) baseEl.textContent = `₹${Number(vault.taxable_base || 0).toFixed(2)}`;
            if (gstEl) gstEl.textContent = `₹${Number(vault.gst_collected || 0).toFixed(2)}`;
            if (feeEl) feeEl.textContent = `₹${Number(vault.platform_commission || 0).toFixed(2)}`;
            if (netEl) netEl.textContent = `₹${Number(vault.technician_net_payable || 0).toFixed(2)}`;

            if (badge) {
                let cls = 'bg-warning text-dark';
                if (vault.dispute_hold) cls = 'bg-danger';
                else if (vault.escrow_status === 'SETTLED_RELEASED') cls = 'bg-success';
                else if (vault.escrow_status === 'REFUNDED_TO_CUSTOMER') cls = 'bg-info text-dark';
                badge.className = `badge fs-6 px-3 py-2 ${cls}`;
                badge.textContent = vault.dispute_hold ? 'DISPUTE HOLD ACTIVE' : vault.escrow_status;
            }

            const isLocked = vault.escrow_status === 'FUNDS_LOCKED';
            if (btnRelease) btnRelease.disabled = !isLocked || Boolean(vault.dispute_hold);
            if (btnDispute) btnDispute.disabled = !isLocked;
            if (btnRefund) btnRefund.disabled = !isLocked;
        }

        async initiateEscrow() {
            const bookingId = document.getElementById('txtEscrowBookingId')?.value?.trim();
            const amount = parseFloat(document.getElementById('txtEscrowAmount')?.value || '0');
            const method = document.getElementById('selEscrowMethod')?.value || 'UPI_SIMULATION';

            try {
                const resp = await fetch(`${this.apiBase}/payments/escrow/initiate`, {
                    method: 'POST',
                    headers: authHeaders(),
                    credentials: 'include',
                    body: JSON.stringify({ booking_id: bookingId, gross_amount: amount, payment_method: method })
                });
                const payload = await resp.json();
                if (!resp.ok || !payload.data) throw new Error(payload.message || `HTTP ${resp.status}`);

                this.showAlert(`Escrow locked for ${payload.data.booking_id}. Customer Handshake OTP issued: ${payload.data.handshake_otp_issued}`, 'success');
                this.selectedVault = payload.data;
                await this.refreshAll();
            } catch (err) {
                this.showAlert(`Escrow lock failed: ${err.message}`, 'danger');
            }
        }

        async releaseEscrow() {
            if (!this.selectedVault) return;
            const otp = document.getElementById('txtCustomerHandshakeOtp')?.value?.trim() || '';
            try {
                const resp = await fetch(`${this.apiBase}/payments/escrow/${encodeURIComponent(this.selectedVault.booking_id)}/release`, {
                    method: 'POST',
                    headers: authHeaders(),
                    credentials: 'include',
                    body: JSON.stringify({ otp })
                });
                const payload = await resp.json();
                if (!resp.ok) throw new Error(payload.message || `HTTP ${resp.status}`);

                this.showAlert(`OTP verified! Settled ₹${payload.data.payout_amount.toFixed(2)} to Technician #${payload.data.technician_id}.`, 'success');
                await this.refreshAll();
            } catch (err) {
                this.showAlert(`Escrow release rejected: ${err.message}`, 'danger');
            }
        }

        async toggleDisputeHold() {
            if (!this.selectedVault) return;
            const nextHold = !this.selectedVault.dispute_hold;
            try {
                const resp = await fetch(`${this.apiBase}/payments/escrow/${encodeURIComponent(this.selectedVault.booking_id)}/dispute-hold`, {
                    method: 'POST',
                    headers: authHeaders(),
                    credentials: 'include',
                    body: JSON.stringify({
                        hold: nextHold,
                        reason: nextHold ? 'Admin compliance review freeze' : 'Supervisor cleared hold'
                    })
                });
                const payload = await resp.json();
                if (!resp.ok) throw new Error(payload.message || `HTTP ${resp.status}`);

                this.showAlert(nextHold ? 'Dispute hold engaged on escrow vault.' : 'Dispute hold cleared.', 'warning');
                await this.refreshAll();
            } catch (err) {
                this.showAlert(`Dispute hold update failed: ${err.message}`, 'danger');
            }
        }

        async refundEscrow() {
            if (!this.selectedVault) return;
            try {
                const resp = await fetch(`${this.apiBase}/payments/escrow/${encodeURIComponent(this.selectedVault.booking_id)}/refund`, {
                    method: 'POST',
                    headers: authHeaders(),
                    credentials: 'include',
                    body: JSON.stringify({ reason: 'Admin authorized full refund from escrow' })
                });
                const payload = await resp.json();
                if (!resp.ok) throw new Error(payload.message || `HTTP ${resp.status}`);

                this.showAlert(`Refunded ₹${payload.data.refunded_amount.toFixed(2)} to customer.`, 'info');
                await this.refreshAll();
            } catch (err) {
                this.showAlert(`Refund failed: ${err.message}`, 'danger');
            }
        }

        async loadLedger() {
            const tbody = document.getElementById('escrowLedgerTableBody');
            if (!tbody) return;
            try {
                const resp = await fetch(`${this.apiBase}/payments/escrow/ledger`, {
                    headers: authHeaders(),
                    credentials: 'include'
                });
                const payload = await resp.json();
                if (!resp.ok || !payload.data) throw new Error(payload.message || `HTTP ${resp.status}`);

                const entries = payload.data.entries || [];
                if (!entries.length) {
                    tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted py-3">No double-entry COA journal postings recorded yet.</td></tr>';
                    return;
                }
                tbody.innerHTML = '';
                entries.forEach(e => {
                    const tr = document.createElement('tr');
                    tr.innerHTML = `
                        <td class="fw-bold font-monospace">${escapeHtml(e.entry_id)}</td>
                        <td class="font-monospace">${escapeHtml(e.reference_id)}</td>
                        <td>${escapeHtml(e.description)}</td>
                        <td class="fw-bold">₹${Number(e.total_amount || 0).toFixed(2)}</td>
                        <td class="small text-muted">${escapeHtml(e.timestamp)}</td>
                    `;
                    tbody.appendChild(tr);
                });
            } catch (err) {
                tbody.innerHTML = `<tr><td colspan="5" class="text-center text-danger py-3">Ledger load error: ${escapeHtml(err.message)}</td></tr>`;
            }
        }
    }

    if (typeof document !== 'undefined') {
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', () => {
                window.fixConnectEscrow = new EscrowVaultViewerController();
            });
        } else {
            window.fixConnectEscrow = new EscrowVaultViewerController();
        }
    }
})();
