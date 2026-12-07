/**
 * FIXCONNECT - Eco Disposal & Recycling Controller
 */

(function () {
    'use strict';

    const API_BASE = '/api/eco-recycling';

    function authHeaders() {
        const token = localStorage.getItem('fixconnect_token') || '';
        const headers = { 'Content-Type': 'application/json' };
        if (token) headers['Authorization'] = `Bearer ${token}`;
        return headers;
    }

    async function loadEcoOverview() {
        const msgEl = document.getElementById('ecoStatusMsg');
        try {
            const resp = await fetch(`${API_BASE}/overview`, { headers: authHeaders() });
            const json = await resp.json();
            if (!resp.ok || !json.success) throw new Error(json.message || 'Failed to load eco pickups');
            const data = json.data || {};
            const pickups = data.pickups || [];
            const credits = data.green_credits || [];

            const listEl = document.getElementById('ecoList');
            listEl.replaceChildren();
            pickups.forEach((p) => {
                const row = document.createElement('div');
                row.className = 'p-3 rounded bg-slate-800/70';
                row.textContent = `#${p.id} [${p.pickup_ref}] ${p.appliance_category} · ${p.estimated_weight_kg} kg [${p.pickup_status}]`;
                listEl.appendChild(row);
            });
            if (msgEl) msgEl.textContent = `Loaded ${pickups.length} pickups and ${credits.length} green credit rewards.`;
        } catch (err) {
            if (msgEl) msgEl.textContent = err.message;
        }
    }

    async function submitPickup(evt) {
        evt.preventDefault();
        const msgEl = document.getElementById('ecoStatusMsg');
        const payload = {
            appliance_category: document.getElementById('applianceCategory').value.trim(),
            estimated_weight_kg: Number(document.getElementById('estimatedWeight').value),
        };
        const resp = await fetch(`${API_BASE}/pickups`, {
            method: 'POST',
            headers: authHeaders(),
            body: JSON.stringify(payload),
        });
        const json = await resp.json();
        if (msgEl) msgEl.textContent = json.message || 'Pickup updated';
        if (resp.ok && json.success) await loadEcoOverview();
    }

    document.addEventListener('DOMContentLoaded', () => {
        const refreshBtn = document.getElementById('refreshEcoBtn');
        const form = document.getElementById('schedulePickupForm');
        if (refreshBtn) refreshBtn.addEventListener('click', loadEcoOverview);
        if (form) form.addEventListener('submit', submitPickup);
        loadEcoOverview();
    });
})();
