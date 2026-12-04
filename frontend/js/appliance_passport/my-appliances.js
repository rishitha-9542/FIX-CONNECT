/**
 * FixConnect Customer Appliance Passport & BER Lifecycle Controller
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

    class AppliancePassportController {
        showAlert(message, type = 'info') {
            const box = document.getElementById('passportAlert');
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

        async loadAppliances() {
            const data = await this.apiFetch('/appliances/my');
            const rows = data?.appliances || [];
            const grid = document.getElementById('passportGrid');
            if (!grid) return;

            grid.innerHTML = rows.length
                ? rows.map((a) => `
                    <div class="asset-tile">
                        <div class="d-flex justify-content-between align-items-center mb-1">
                            <strong>${escapeHtml(a.nickname)}</strong>
                            <span class="badge bg-primary">Health ${escapeHtml(a.health_score)}/100</span>
                        </div>
                        <div class="small text-muted">${escapeHtml(a.passport_code)} • ${escapeHtml(a.brand)} ${escapeHtml(a.model_number)}</div>
                        <div class="small mt-1">Serial: <code>${escapeHtml(a.serial_number)}</code> | Repair Spend: Rs ${escapeHtml(a.cumulative_repair_spend)}</div>
                        <div class="small text-muted mb-2">Status: ${escapeHtml(a.status)}</div>
                        <div class="d-flex gap-2 flex-wrap">
                            <button class="btn btn-outline-primary btn-sm" data-ber="${escapeHtml(a.id)}">Evaluate BER</button>
                            <button class="btn btn-outline-success btn-sm" data-quote="${escapeHtml(a.id)}">Trade-In Quote</button>
                            <button class="btn btn-outline-secondary btn-sm" data-history="${escapeHtml(a.id)}">History</button>
                        </div>
                    </div>
                `).join('')
                : '<div class="text-muted small">No appliances registered yet.</div>';

            grid.querySelectorAll('[data-ber]').forEach((btn) => {
                btn.addEventListener('click', () => this.evaluateBer(Number(btn.getAttribute('data-ber'))));
            });
            grid.querySelectorAll('[data-quote]').forEach((btn) => {
                btn.addEventListener('click', () => this.requestQuote(Number(btn.getAttribute('data-quote'))));
            });
            grid.querySelectorAll('[data-history]').forEach((btn) => {
                btn.addEventListener('click', () => this.loadDetail(Number(btn.getAttribute('data-history'))));
            });
        }

        async evaluateBer(id) {
            try {
                const res = await this.apiFetch(`/appliances/${id}/ber-evaluate`, {
                    method: 'POST',
                    body: JSON.stringify({ proposed_repair_cost: 6500 }),
                });
                document.getElementById('passportDetailSection').style.display = 'block';
                document.getElementById('selPassportTitle').textContent = res.passport_code;
                document.getElementById('berResultBox').textContent =
                    `Recommendation: ${res.recommendation} | Depreciated Value: Rs ${res.depreciated_replacement_value} | ` +
                    `Repair Ratio: ${(res.repair_to_value_ratio * 100).toFixed(1)}% | Trade-In Credit Est.: Rs ${res.estimated_trade_in_credit}`;
            } catch (err) {
                this.showAlert(err.message, 'danger');
            }
        }

        async requestQuote(id) {
            try {
                const q = await this.apiFetch(`/appliances/${id}/trade-in-quote`, {
                    method: 'POST',
                    body: JSON.stringify({ proposed_repair_cost: 6500 }),
                });
                document.getElementById('passportDetailSection').style.display = 'block';
                document.getElementById('berResultBox').textContent =
                    `Quote ${q.quote_code}: Trade-In Rs ${q.trade_in_value} + E-Waste Bonus Rs ${q.ewaste_recycling_bonus} = ` +
                    `Total Credit Rs ${q.total_credit} (Cert: ${q.certificate_hash.slice(0, 12)})`;
            } catch (err) {
                this.showAlert(err.message, 'danger');
            }
        }

        async loadDetail(id) {
            try {
                const detail = await this.apiFetch(`/appliances/${id}`);
                document.getElementById('passportDetailSection').style.display = 'block';
                document.getElementById('selPassportTitle').textContent = `${detail.passport_code} (${detail.nickname})`;
                const events = detail.service_events || [];
                document.getElementById('passportEventsBox').innerHTML = events.length
                    ? events.map((e) => `<div class="border-bottom py-1"><strong>${escapeHtml(e.event_date)}</strong> — ${escapeHtml(e.event_type)} (Rs ${escapeHtml(e.repair_cost)}, Health ${escapeHtml(e.health_score_after)})</div>`).join('')
                    : 'No logged service events yet.';
            } catch (err) {
                this.showAlert(err.message, 'danger');
            }
        }

        bindEvents() {
            document.getElementById('passportRegisterForm')?.addEventListener('submit', async (ev) => {
                ev.preventDefault();
                try {
                    const tdsRaw = document.getElementById('numTdsPpm').value;
                    const created = await this.apiFetch('/appliances', {
                        method: 'POST',
                        body: JSON.stringify({
                            nickname: document.getElementById('txtNick').value,
                            device_category: document.getElementById('selAppCategory').value,
                            brand: document.getElementById('txtBrand').value,
                            model_number: document.getElementById('txtModel').value,
                            serial_number: document.getElementById('txtSerial').value,
                            purchase_date: document.getElementById('txtPurchaseDate').value,
                            purchase_price: document.getElementById('numPurchasePrice').value,
                            pincode: document.getElementById('txtAppPin').value || null,
                            water_tds_ppm: tdsRaw ? Number(tdsRaw) : null,
                        }),
                    });
                    ev.target.reset();
                    this.showAlert(`Registered passport ${created.passport_code}.`, 'success');
                    await this.loadAppliances();
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });
        }

        async init() {
            this.bindEvents();
            try {
                await this.loadAppliances();
            } catch (err) {
                this.showAlert(err.message, 'danger');
            }
        }
    }

    if (typeof document !== 'undefined') {
        document.addEventListener('DOMContentLoaded', () => {
            const ctrl = new AppliancePassportController();
            ctrl.init();
        });
    }
})();
