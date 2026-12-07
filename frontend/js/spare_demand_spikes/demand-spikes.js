/**
 * FIXCONNECT - Spare Demand Spikes Admin Controller
 */

(function () {
    'use strict';

    const API_BASE = '/api/demand-spikes';

    function authHeaders() {
        const token = localStorage.getItem('fixconnect_token') || '';
        const headers = { 'Content-Type': 'application/json' };
        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }
        return headers;
    }

    async function loadOverview() {
        const msgEl = document.getElementById('spikeStatusMsg');
        try {
            const resp = await fetch(`${API_BASE}/overview`, { headers: authHeaders() });
            const json = await resp.json();
            if (!resp.ok || !json.success) {
                throw new Error(json.message || 'Failed to load spike overview');
            }
            const data = json.data || {};
            const signals = data.signals || [];
            const overrides = data.overrides || [];
            const triggers = data.emergency_pos || [];

            document.getElementById('activeSignalsCount').textContent = String(signals.length);
            document.getElementById('overridesCount').textContent = String(overrides.length);
            document.getElementById('emergencyPosCount').textContent = String(triggers.length);

            const container = document.getElementById('spikeOverviewTable');
            container.replaceChildren();
            signals.forEach((sig) => {
                const row = document.createElement('div');
                row.className = 'p-3 rounded bg-slate-800/70 flex justify-between items-center';
                row.textContent = `#${sig.id} [${sig.signal_ref}] ${sig.city_code} · ${sig.condition_type} (${sig.severity_multiplier}x)`;
                container.appendChild(row);
            });
            triggers.forEach((po) => {
                const row = document.createElement('div');
                row.className = 'p-3 rounded bg-rose-950/50 border border-rose-900 flex justify-between items-center';
                row.textContent = `PO ${po.trigger_ref}: ${po.sku_code} x${po.qty_ordered} · INR ${po.estimated_cost_inr}`;
                container.appendChild(row);
            });
            if (msgEl) {
                msgEl.textContent = `Loaded ${signals.length} active signals and ${triggers.length} emergency PO triggers.`;
            }
        } catch (err) {
            if (msgEl) {
                msgEl.textContent = err.message;
            }
        }
    }

    async function publishSignal(evt) {
        evt.preventDefault();
        const msgEl = document.getElementById('spikeStatusMsg');
        const payload = {
            city_code: document.getElementById('cityCode').value.trim(),
            condition_type: document.getElementById('conditionType').value,
            severity_multiplier: Number(document.getElementById('severityMultiplier').value),
        };
        const resp = await fetch(`${API_BASE}/signals`, {
            method: 'POST',
            headers: authHeaders(),
            body: JSON.stringify(payload),
        });
        const json = await resp.json();
        if (msgEl) {
            msgEl.textContent = json.message || (json.success ? 'Signal published' : 'Signal failed');
        }
        if (resp.ok && json.success) {
            await loadOverview();
        }
    }

    async function applyOverride(evt) {
        evt.preventDefault();
        const msgEl = document.getElementById('spikeStatusMsg');
        const payload = {
            signal_id: Number(document.getElementById('signalId').value),
            sku_code: document.getElementById('skuCode').value.trim(),
            base_buffer_qty: Number(document.getElementById('baseBuffer').value),
            current_stock_qty: Number(document.getElementById('currentStock').value),
            unit_cost_inr: Number(document.getElementById('unitCost').value),
        };
        const resp = await fetch(`${API_BASE}/overrides`, {
            method: 'POST',
            headers: authHeaders(),
            body: JSON.stringify(payload),
        });
        const json = await resp.json();
        if (msgEl) {
            msgEl.textContent = json.message || (json.success ? 'Override applied' : 'Override failed');
        }
        if (resp.ok && json.success) {
            await loadOverview();
        }
    }

    document.addEventListener('DOMContentLoaded', () => {
        const refreshBtn = document.getElementById('refreshSpikesBtn');
        const sigForm = document.getElementById('publishSignalForm');
        const ovrForm = document.getElementById('applyOverrideForm');
        if (refreshBtn) refreshBtn.addEventListener('click', loadOverview);
        if (sigForm) sigForm.addEventListener('submit', publishSignal);
        if (ovrForm) ovrForm.addEventListener('submit', applyOverride);
        loadOverview();
    });
})();
