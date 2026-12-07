/**
 * FIXCONNECT - Customer Health Index Controller
 */

(function () {
    'use strict';

    const API_BASE = '/api/customer-health';

    function authHeaders() {
        const token = localStorage.getItem('fixconnect_token') || '';
        const headers = { 'Content-Type': 'application/json' };
        if (token) headers['Authorization'] = `Bearer ${token}`;
        return headers;
    }

    async function loadHealthOverview() {
        const msgEl = document.getElementById('healthStatusMsg');
        try {
            const resp = await fetch(`${API_BASE}/overview`, { headers: authHeaders() });
            const json = await resp.json();
            if (!resp.ok || !json.success) {
                throw new Error(json.message || 'Failed to load customer health');
            }
            const data = json.data || {};
            const snapshots = data.snapshots || [];
            const offers = data.offers || [];
            const outcomes = data.outcomes || [];

            document.getElementById('snapshotCount').textContent = String(snapshots.length);
            document.getElementById('offerCount').textContent = String(offers.length);
            document.getElementById('outcomeCount').textContent = String(outcomes.filter((o) => o.retained).length);

            const listEl = document.getElementById('healthList');
            listEl.replaceChildren();
            snapshots.forEach((s) => {
                const row = document.createElement('div');
                row.className = 'p-3 rounded bg-slate-800/70 flex justify-between items-center';
                row.textContent = `#${s.id} [${s.snapshot_ref}] Customer #${s.customer_id} · Score ${s.health_score}/100 [${s.risk_tier}]`;
                listEl.appendChild(row);
            });
            if (msgEl) msgEl.textContent = `Loaded ${snapshots.length} snapshots and ${offers.length} proactive offers.`;
        } catch (err) {
            if (msgEl) msgEl.textContent = err.message;
        }
    }

    async function submitEvaluate(evt) {
        evt.preventDefault();
        const msgEl = document.getElementById('healthStatusMsg');
        const payload = {
            customer_id: Number(document.getElementById('customerId').value),
            cancellations_90d: Number(document.getElementById('cancellations90d').value),
            nps_rating: Number(document.getElementById('npsRating').value),
        };
        const resp = await fetch(`${API_BASE}/evaluate`, {
            method: 'POST',
            headers: authHeaders(),
            body: JSON.stringify(payload),
        });
        const json = await resp.json();
        if (msgEl) msgEl.textContent = json.message || 'Evaluated customer';
        if (resp.ok && json.success) await loadHealthOverview();
    }

    document.addEventListener('DOMContentLoaded', () => {
        const refreshBtn = document.getElementById('refreshHealthBtn');
        const evalForm = document.getElementById('evaluateHealthForm');
        if (refreshBtn) refreshBtn.addEventListener('click', loadHealthOverview);
        if (evalForm) evalForm.addEventListener('submit', submitEvaluate);
        loadHealthOverview();
    });
})();
