/**
 * FixConnect - Statutory Tax Withholding, Form 16A & Form 26Q Manager
 * Connects tax-withholding.html to /api/tax-withholding/... REST endpoints.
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

    class TaxWithholdingController {
        constructor() {
            this.apiBase = resolveApiBaseUrl();
            this.profiles = [];
            this.init();
        }

        async init() {
            this.bindEvents();
            await this.loadProfiles();
        }

        bindEvents() {
            document.getElementById('btnSaveTaxProfile')?.addEventListener('click', () => this.saveProfile());
            document.getElementById('btnCalculateTds')?.addEventListener('click', () => this.simulateTds());
            document.getElementById('btnPostTdsDeduction')?.addEventListener('click', () => this.postDeduction());
            document.getElementById('btnReconcileBookingsTds')?.addEventListener('click', () => this.reconcileBookings());
            document.getElementById('btnExportTdsQuarterly')?.addEventListener('click', () => this.loadForm26Q());
        }

        showAlert(message, type = 'success') {
            const el = document.getElementById('taxActionAlert');
            if (!el) return;
            el.className = `alert alert-${type} mb-4`;
            el.textContent = message;
            el.style.display = 'block';
        }

        async loadProfiles() {
            const tbody = document.getElementById('contractorTaxTableBody');
            try {
                const resp = await fetch(`${this.apiBase}/tax-withholding/profiles`, {
                    headers: authHeaders(),
                    credentials: 'include'
                });
                const payload = await resp.json();
                if (!resp.ok || !payload.data) throw new Error(payload.message || `HTTP ${resp.status}`);

                const d = payload.data;
                this.profiles = d.profiles || [];
                const countEl = document.getElementById('monitoredContractorsCount');
                const verifiedEl = document.getElementById('lblVerifiedPanBadge');
                const tanEl = document.getElementById('lblDeductorTan');
                if (tanEl && d.deductor_tan) tanEl.textContent = d.deductor_tan;
                if (countEl) countEl.textContent = String(d.total_contractors);
                if (verifiedEl) verifiedEl.textContent = `${d.verified_pan_count} PAN Verified`;

                this.renderProfilesTable();
                this.populateContractorDropdown();
                if (this.profiles.length) {
                    await this.loadForm16A(this.profiles[0].technician_id);
                }
            } catch (err) {
                if (tbody) {
                    tbody.innerHTML = `<tr><td colspan="8" class="text-center text-danger py-3">Failed to load tax profiles: ${escapeHtml(err.message)}</td></tr>`;
                }
            }
        }

        renderProfilesTable() {
            const tbody = document.getElementById('contractorTaxTableBody');
            if (!tbody) return;
            if (!this.profiles.length) {
                tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted py-3">No contractor tax profiles registered yet.</td></tr>';
                return;
            }
            tbody.innerHTML = '';
            this.profiles.forEach(c => {
                const tr = document.createElement('tr');
                const thresholdBadge = c.threshold_reached
                    ? '<span class="badge bg-warning text-dark">Threshold Exceeded</span>'
                    : '<span class="badge bg-light text-dark border">Under Limit</span>';
                tr.innerHTML = `
                    <td><span class="code-pill">#${Number(c.technician_id)}</span></td>
                    <td><strong>${escapeHtml(c.full_name)}</strong></td>
                    <td><code>${escapeHtml(c.pan || 'MISSING')}</code> ${c.is_pan_verified ? '✓' : '⚠️'}</td>
                    <td><span class="badge ${c.entity_type === 'COMPANY' ? 'bg-info' : 'bg-secondary'}">${escapeHtml(c.entity_type)}</span></td>
                    <td>₹${Number(c.fy_cumulative_payout || 0).toLocaleString('en-IN')}</td>
                    <td>₹${Number(c.fy_cumulative_tds || 0).toLocaleString('en-IN')}</td>
                    <td>${thresholdBadge}</td>
                    <td><button class="btn btn-sm btn-outline-primary" data-tech-id="${Number(c.technician_id)}">Form 16A</button></td>
                `;
                tr.querySelector('button').addEventListener('click', () => this.loadForm16A(c.technician_id));
                tbody.appendChild(tr);
            });
        }

        populateContractorDropdown() {
            const sel = document.getElementById('calcTechSelect');
            if (!sel) return;
            sel.innerHTML = this.profiles.map(c =>
                `<option value="${Number(c.technician_id)}">${escapeHtml(c.full_name)} (#${Number(c.technician_id)} - ${escapeHtml(c.entity_type)})</option>`
            ).join('');
        }

        async saveProfile() {
            const techId = parseInt(document.getElementById('txtProfileTechId')?.value || '0', 10);
            const fullName = document.getElementById('txtProfileName')?.value?.trim();
            const pan = document.getElementById('txtProfilePan')?.value?.trim()?.toUpperCase();
            const entityType = document.getElementById('selProfileEntity')?.value || 'INDIVIDUAL';

            try {
                const resp = await fetch(`${this.apiBase}/tax-withholding/profiles`, {
                    method: 'POST',
                    headers: authHeaders(),
                    credentials: 'include',
                    body: JSON.stringify({
                        technician_id: techId,
                        full_name: fullName,
                        pan_number: pan,
                        entity_type: entityType
                    })
                });
                const payload = await resp.json();
                if (!resp.ok) throw new Error(payload.message || `HTTP ${resp.status}`);

                this.showAlert(`Saved PAN profile for Technician #${techId}. Verified PAN: ${payload.data.is_pan_verified}`, 'success');
                await this.loadProfiles();
            } catch (err) {
                this.showAlert(`Failed to save profile: ${err.message}`, 'danger');
            }
        }

        async simulateTds() {
            const techId = parseInt(document.getElementById('calcTechSelect')?.value || '0', 10);
            const grossAmount = parseFloat(document.getElementById('calcGrossAmount')?.value || '0');
            try {
                const resp = await fetch(`${this.apiBase}/tax-withholding/simulate`, {
                    method: 'POST',
                    headers: authHeaders(),
                    credentials: 'include',
                    body: JSON.stringify({ technician_id: techId, gross_amount: grossAmount })
                });
                const payload = await resp.json();
                if (!resp.ok || !payload.data) throw new Error(payload.message || `HTTP ${resp.status}`);

                const r = payload.data;
                document.getElementById('calcApplicableRate').textContent = `${Number(r.applicable_tds_rate_pct).toFixed(1)}%`;
                document.getElementById('calcTdsDeducted').textContent = `₹${Number(r.tds_amount_deducted).toLocaleString('en-IN')}`;
                document.getElementById('calcNetPaid').textContent = `₹${Number(r.net_payout_amount).toLocaleString('en-IN')}`;
                document.getElementById('calcSectionCode').textContent = r.tds_section;
                const box = document.getElementById('calcResultContainer');
                if (box) box.style.display = 'block';
            } catch (err) {
                this.showAlert(`TDS simulation error: ${err.message}`, 'danger');
            }
        }

        async postDeduction() {
            const techId = parseInt(document.getElementById('calcTechSelect')?.value || '0', 10);
            const grossAmount = parseFloat(document.getElementById('calcGrossAmount')?.value || '0');
            const bookingId = document.getElementById('calcBookingId')?.value?.trim();
            try {
                const resp = await fetch(`${this.apiBase}/tax-withholding/deduct`, {
                    method: 'POST',
                    headers: authHeaders(),
                    credentials: 'include',
                    body: JSON.stringify({ technician_id: techId, booking_id: bookingId, gross_amount: grossAmount })
                });
                const payload = await resp.json();
                if (!resp.ok || !payload.data) throw new Error(payload.message || `HTTP ${resp.status}`);

                this.showAlert(`Recorded TDS deduction ${payload.data.deduction_id} (₹${payload.data.tds_amount_deducted.toFixed(2)}).`, 'success');
                await this.loadProfiles();
            } catch (err) {
                this.showAlert(`Failed to record TDS deduction: ${err.message}`, 'danger');
            }
        }

        async reconcileBookings() {
            try {
                const resp = await fetch(`${this.apiBase}/tax-withholding/reconcile`, {
                    method: 'POST',
                    headers: authHeaders(),
                    credentials: 'include'
                });
                const payload = await resp.json();
                if (!resp.ok || !payload.data) throw new Error(payload.message || `HTTP ${resp.status}`);

                this.showAlert(
                    `Reconciled ${payload.data.reconciled_count} booking(s) into TDS ledger (${payload.data.skipped_count} skipped).`,
                    'info'
                );
                await this.loadProfiles();
            } catch (err) {
                this.showAlert(`Booking reconciliation failed: ${err.message}`, 'danger');
            }
        }

        async loadForm16A(techId) {
            try {
                const resp = await fetch(`${this.apiBase}/tax-withholding/technicians/${Number(techId)}/form16a`, {
                    headers: authHeaders(),
                    credentials: 'include'
                });
                const payload = await resp.json();
                if (!resp.ok || !payload.data) throw new Error(payload.message || `HTTP ${resp.status}`);

                const cert = payload.data;
                document.getElementById('f16CertificateNo').textContent = `${cert.certificate_number} (${cert.quarter} FY ${cert.financial_year})`;
                document.getElementById('f16DeductorTan').textContent = cert.deductor_tan;
                document.getElementById('f16DeducteeName').textContent = cert.deductee_name;
                document.getElementById('f16DeducteePan').textContent = cert.deductee_pan;

                const body = document.getElementById('f16BreakdownBody');
                if (body) {
                    if (!cert.quarterly_breakdown.length) {
                        body.innerHTML = '<tr><td colspan="4" class="text-center text-muted">No withholdings in this quarter yet.</td></tr>';
                    } else {
                        body.innerHTML = cert.quarterly_breakdown.map(item => `
                            <tr>
                                <td class="font-monospace">${escapeHtml(item.booking_id)}</td>
                                <td>₹${Number(item.gross || 0).toFixed(2)}</td>
                                <td>₹${Number(item.tds || 0).toFixed(2)}</td>
                                <td>${escapeHtml(item.section)}</td>
                            </tr>
                        `).join('');
                    }
                }
            } catch (err) {
                this.showAlert(`Failed to load Form 16A: ${err.message}`, 'warning');
            }
        }

        async loadForm26Q() {
            try {
                const resp = await fetch(`${this.apiBase}/tax-withholding/form26q`, {
                    headers: authHeaders(),
                    credentials: 'include'
                });
                const payload = await resp.json();
                if (!resp.ok || !payload.data) throw new Error(payload.message || `HTTP ${resp.status}`);

                const q = payload.data;
                this.showAlert(
                    `Form 26Q (${q.deductor_tan}): ${q.total_deductions_count} entries, ₹${q.total_tds_deducted_inr.toFixed(2)} deducted, ₹${q.pending_challan_deposit_inr.toFixed(2)} pending NSDL deposit.`,
                    'success'
                );
            } catch (err) {
                this.showAlert(`Form 26Q error: ${err.message}`, 'danger');
            }
        }
    }

    if (typeof document !== 'undefined') {
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', () => {
                window.fixConnectTaxWithholding = new TaxWithholdingController();
            });
        } else {
            window.fixConnectTaxWithholding = new TaxWithholdingController();
        }
    }
})();
