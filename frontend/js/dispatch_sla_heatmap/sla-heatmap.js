/**
 * FIXCONNECT - Dispatch SLA Heatmap Controller
 */

(function () {
    'use strict';

    const API_BASE = '/api/sla-heatmap';

    function authHeaders() {
        const token = localStorage.getItem('fixconnect_token') || '';
        const headers = { 'Content-Type': 'application/json' };
        if (token) headers['Authorization'] = `Bearer ${token}`;
        return headers;
    }

    async function loadSlaOverview() {
        const msgEl = document.getElementById('slaStatusMsg');
        try {
            const resp = await fetch(`${API_BASE}/overview`, { headers: authHeaders() });
            const json = await resp.json();
            if (!resp.ok || !json.success) throw new Error(json.message || 'Failed to load SLA heatmap');
            const data = json.data || {};
            const buckets = data.buckets || [];
            const alerts = data.alerts || [];

            const listEl = document.getElementById('slaList');
            listEl.replaceChildren();
            buckets.forEach((b) => {
                const row = document.createElement('div');
                row.className = 'p-3 rounded bg-slate-800/70';
                row.textContent = `#${b.id} Pincode ${b.pincode} (${b.hour_slot}) · ${b.avg_dispatch_mins}m / ${b.sla_target_mins}m [${b.breach_level}]`;
                listEl.appendChild(row);
            });
            if (msgEl) msgEl.textContent = `Loaded ${buckets.length} zone buckets and ${alerts.length} SLA breach alerts.`;
        } catch (err) {
            if (msgEl) msgEl.textContent = err.message;
        }
    }

    async function submitSample(evt) {
        evt.preventDefault();
        const msgEl = document.getElementById('slaStatusMsg');
        const payload = {
            pincode: document.getElementById('pincode').value.trim(),
            hour_slot: document.getElementById('hourSlot').value.trim(),
            booking_ref: `BK-UI-${Date.now()}`,
            dispatch_mins: Number(document.getElementById('dispatchMins').value),
        };
        const resp = await fetch(`${API_BASE}/samples`, {
            method: 'POST',
            headers: authHeaders(),
            body: JSON.stringify(payload),
        });
        const json = await resp.json();
        if (msgEl) msgEl.textContent = json.message || 'Sample saved';
        if (resp.ok && json.success) await loadSlaOverview();
    }

    document.addEventListener('DOMContentLoaded', () => {
        const refreshBtn = document.getElementById('refreshSlaBtn');
        const form = document.getElementById('recordSampleForm');
        if (refreshBtn) refreshBtn.addEventListener('click', loadSlaOverview);
        if (form) form.addEventListener('submit', submitSample);
        loadSlaOverview();
    });
})();
