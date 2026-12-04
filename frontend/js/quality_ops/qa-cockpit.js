/**
 * FixConnect Quality Ops & CAPA Rework Frontend Controller
 * Powers both /admin/capa-rework.html and /admin/quality-audit.html live metrics.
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

    class QualityOpsController {
        showAlert(message, type = 'info') {
            const el = document.getElementById('qaAlert');
            if (!el) return;
            el.className = `alert alert-${type} mb-3`;
            el.textContent = message;
            el.style.display = 'block';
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
            const ov = await this.apiFetch('/qa/analytics/overview');
            const set = (id, text) => {
                const el = document.getElementById(id);
                if (el) el.textContent = text;
            };
            set('kpiQaTotal', String(ov.total_audits ?? 0));
            set('kpiQaPassRate', `${ov.qa_pass_rate_pct ?? 100}%`);
            set('kpiQaOpenCapas', String(ov.open_capa_count ?? 0));
            set('kpiQaActiveHolds', String(ov.active_quality_holds ?? 0));
        }

        async loadRuns() {
            const tbody = document.getElementById('qaAuditRunsBody');
            if (!tbody) return;
            const data = await this.apiFetch('/qa/runs');
            const rows = data?.runs || [];
            if (!rows.length) return;
            tbody.innerHTML = rows.map((r) => `
                <tr>
                    <td class="fw-bold">#${escapeHtml(r.booking_id)}</td>
                    <td>Tech #${escapeHtml(r.technician_id)}</td>
                    <td>${escapeHtml(r.device_category)}</td>
                    <td>${escapeHtml(r.sampling_reason)}</td>
                    <td><span class="badge ${r.passed ? 'bg-success' : 'bg-danger'}">${escapeHtml(r.compliance_score_pct)}% (${r.passed ? 'PASS' : 'FAIL'})</span></td>
                    <td>${escapeHtml(r.audited_at || '')}</td>
                    <td><a href="/admin/capa-rework.html" class="btn btn-outline-primary btn-sm">Inspect</a></td>
                </tr>
            `).join('');
        }

        async loadCapas() {
            const tbody = document.getElementById('qaCapaTableBody');
            if (!tbody) return;
            const data = await this.apiFetch('/qa/capa');
            const rows = data?.capas || [];
            tbody.innerHTML = rows.map((c) => `
                <tr>
                    <td><strong>${escapeHtml(c.capa_code)}</strong></td>
                    <td>${escapeHtml(c.booking_id)}</td>
                    <td>Tech #${escapeHtml(c.technician_id)}</td>
                    <td><span class="badge bg-warning text-dark">${escapeHtml(c.severity)}</span></td>
                    <td class="small">${escapeHtml(c.defect_summary)}</td>
                    <td><span class="badge bg-secondary">${escapeHtml(c.status)}</span></td>
                    <td>
                        ${c.status !== 'VERIFIED_CLOSED'
                            ? `<button class="btn btn-outline-success btn-sm" data-close-capa="${escapeHtml(c.id)}">Verify &amp; Close</button>`
                            : 'Closed'}
                    </td>
                </tr>
            `).join('') || '<tr><td colspan="7" class="text-muted">No CAPA rework orders open.</td></tr>';

            tbody.querySelectorAll('[data-close-capa]').forEach((btn) => {
                btn.addEventListener('click', async () => {
                    const id = Number(btn.getAttribute('data-close-capa'));
                    try {
                        await this.apiFetch(`/qa/capa/${id}/transition`, {
                            method: 'POST',
                            body: JSON.stringify({
                                status: 'VERIFIED_CLOSED',
                                corrective_action: 'Field rework verified via QA console.',
                            }),
                        });
                        await Promise.all([this.loadCapas(), this.loadOverview()]);
                        this.showAlert(`CAPA #${id} verified closed.`, 'success');
                    } catch (err) {
                        this.showAlert(err.message, 'danger');
                    }
                });
            });
        }

        async loadHolds() {
            const tbody = document.getElementById('qaHoldTableBody');
            if (!tbody) return;
            const data = await this.apiFetch('/qa/holds');
            const rows = data?.holds || [];
            tbody.innerHTML = rows.map((h) => `
                <tr>
                    <td>#${escapeHtml(h.id)}</td>
                    <td>Tech #${escapeHtml(h.technician_id)}</td>
                    <td>${escapeHtml(h.failed_audit_count_30d)}</td>
                    <td class="small">${escapeHtml(h.reason)}</td>
                    <td><span class="badge bg-danger">${escapeHtml(h.status)}</span></td>
                    <td>
                        ${h.status !== 'REINSTATED'
                            ? `<button class="btn btn-outline-primary btn-sm" data-reinstate="${escapeHtml(h.id)}">Reinstate</button>`
                            : 'Reinstated'}
                    </td>
                </tr>
            `).join('') || '<tr><td colspan="6" class="text-muted">No quality holds active.</td></tr>';

            tbody.querySelectorAll('[data-reinstate]').forEach((btn) => {
                btn.addEventListener('click', async () => {
                    const id = Number(btn.getAttribute('data-reinstate'));
                    try {
                        await this.apiFetch(`/qa/holds/${id}/reinstate`, {
                            method: 'POST',
                            body: JSON.stringify({ reinstatement_notes: 'All CAPAs closed and retraining passed.' }),
                        });
                        await Promise.all([this.loadHolds(), this.loadOverview()]);
                        this.showAlert(`Quality hold #${id} reinstated.`, 'success');
                    } catch (err) {
                        this.showAlert(err.message, 'danger');
                    }
                });
            });
        }

        bindEvents() {
            document.getElementById('qaRunForm')?.addEventListener('submit', async (ev) => {
                ev.preventDefault();
                const cat = document.getElementById('selQaCategory').value;
                const prefix = cat === 'REFRIGERATOR' ? 'REF_Q' : (cat === 'WASHING_MACHINE' ? 'WM_Q' : 'AC_Q');
                const responses = {};
                for (let i = 1; i <= 5; i++) responses[`${prefix}${i}`] = true;
                try {
                    const res = await this.apiFetch('/qa/runs', {
                        method: 'POST',
                        body: JSON.stringify({
                            booking_id: document.getElementById('txtQaBookingId').value,
                            technician_id: Number(document.getElementById('numQaTechId').value),
                            device_category: cat,
                            checklist_responses: responses,
                            telemetry_metrics: cat === 'AIR_CONDITIONER'
                                ? { delta_t_c: Number(document.getElementById('numDeltaT').value) }
                                : {},
                        }),
                    });
                    this.showAlert(
                        `Recorded ${res.audit_run.audit_code}: ${res.audit_run.passed ? 'PASS' : 'FAIL (CAPA opened)'}.`,
                        res.audit_run.passed ? 'success' : 'warning'
                    );
                    await Promise.all([this.loadOverview(), this.loadCapas(), this.loadHolds(), this.loadRuns()]);
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });

            document.getElementById('btnExportQaCsv')?.addEventListener('click', () => {
                window.open(`${resolveApiBaseUrl()}/qa/analytics/audits.csv`, '_blank');
            });
        }

        async init() {
            this.bindEvents();
            try {
                await Promise.all([this.loadOverview(), this.loadCapas(), this.loadHolds(), this.loadRuns()]);
            } catch (err) {
                this.showAlert(err.message, 'danger');
            }
        }
    }

    if (typeof document !== 'undefined') {
        document.addEventListener('DOMContentLoaded', () => {
            const ctrl = new QualityOpsController();
            ctrl.init();
        });
    }
})();
