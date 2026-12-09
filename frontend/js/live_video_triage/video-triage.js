/**
 * FIXCONNECT - Live Video Triage Controller
 */

(function () {
    'use strict';

    const API_BASE = '/api/video-triage';

    function authHeaders() {
        const token = localStorage.getItem('fixconnect_token') || '';
        const headers = { 'Content-Type': 'application/json' };
        if (token) headers['Authorization'] = `Bearer ${token}`;
        return headers;
    }

    async function loadTriageOverview() {
        const msgEl = document.getElementById('triageStatusMsg');
        try {
            const resp = await fetch(`${API_BASE}/overview`, { headers: authHeaders() });
            const json = await resp.json();
            if (!resp.ok || !json.success) {
                throw new Error(json.message || 'Failed to load video triage queue');
            }
            const data = json.data || {};
            const kpis = data.kpis || {};
            const sessions = data.sessions || [];
            const prestages = data.prestages || [];

            document.getElementById('triageTotalCount').textContent = String(kpis.total_sessions || 0);
            document.getElementById('triageDiyCount').textContent = String(kpis.diy_avoided_visits || 0);
            document.getElementById('triagePrestageCount').textContent = String(kpis.staged_parts_orders || 0);
            document.getElementById('triageAvgRating').textContent = Number(kpis.avg_rating || 0).toFixed(1);

            const listEl = document.getElementById('triageList');
            listEl.replaceChildren();
            sessions.forEach((s) => {
                const row = document.createElement('div');
                row.className = 'p-3 rounded bg-slate-800/70 flex justify-between items-center';
                row.textContent = `#${s.id} [${s.session_ref}] ${s.appliance_type} · ${s.symptom_summary} [${s.status}] (Fee: INR ${s.booking_fee_inr})`;
                listEl.appendChild(row);
            });
            prestages.forEach((p) => {
                const row = document.createElement('div');
                row.className = 'p-3 rounded bg-amber-950/40 border border-amber-900 flex justify-between items-center';
                row.textContent = `Pre-Stage ${p.prestage_ref}: Session #${p.session_id} · ${p.sku_code} x${p.qty_reserved} @ ${p.hub_code}`;
                listEl.appendChild(row);
            });
            if (msgEl) msgEl.textContent = `Loaded ${sessions.length} triage sessions and ${prestages.length} pre-staged part kits.`;
        } catch (err) {
            if (msgEl) msgEl.textContent = err.message;
        }
    }

    async function submitSession(evt) {
        evt.preventDefault();
        const msgEl = document.getElementById('triageStatusMsg');
        const payload = {
            appliance_type: document.getElementById('applianceType').value,
            symptom_summary: document.getElementById('symptomSummary').value.trim(),
        };
        const resp = await fetch(`${API_BASE}/sessions`, {
            method: 'POST',
            headers: authHeaders(),
            body: JSON.stringify(payload),
        });
        const json = await resp.json();
        if (msgEl) msgEl.textContent = json.message || 'Session submitted';
        if (resp.ok && json.success) {
            document.getElementById('symptomSummary').value = '';
            await loadTriageOverview();
        }
    }

    async function submitAssessment(evt) {
        evt.preventDefault();
        const msgEl = document.getElementById('triageStatusMsg');
        const sessionId = Number(document.getElementById('assessSessionId').value);
        const payload = {
            probable_fault_code: document.getElementById('faultCode').value.trim(),
            verdict: document.getElementById('triageVerdict').value,
            prestage_sku: document.getElementById('prestageSku').value.trim(),
            prestage_qty: 1,
            prestage_unit_inr: 650,
        };
        const resp = await fetch(`${API_BASE}/sessions/${sessionId}/assess`, {
            method: 'POST',
            headers: authHeaders(),
            body: JSON.stringify(payload),
        });
        const json = await resp.json();
        if (msgEl) msgEl.textContent = json.message || 'Assessment submitted';
        if (resp.ok && json.success) await loadTriageOverview();
    }

    document.addEventListener('DOMContentLoaded', () => {
        const refreshBtn = document.getElementById('refreshTriageBtn');
        const createForm = document.getElementById('createTriageForm');
        const assessForm = document.getElementById('assessTriageForm');
        if (refreshBtn) refreshBtn.addEventListener('click', loadTriageOverview);
        if (createForm) createForm.addEventListener('submit', submitSession);
        if (assessForm) assessForm.addEventListener('submit', submitAssessment);
        loadTriageOverview();
    });
})();
