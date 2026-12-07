/**
 * FIXCONNECT - Promo Budget Controls Controller
 */

(function () {
    'use strict';

    const API_BASE = '/api/promo-budgets';

    function authHeaders() {
        const token = localStorage.getItem('fixconnect_token') || '';
        const headers = { 'Content-Type': 'application/json' };
        if (token) headers['Authorization'] = `Bearer ${token}`;
        return headers;
    }

    async function loadPromoOverview() {
        const msgEl = document.getElementById('promoStatusMsg');
        try {
            const resp = await fetch(`${API_BASE}/overview`, { headers: authHeaders() });
            const json = await resp.json();
            if (!resp.ok || !json.success) throw new Error(json.message || 'Failed to load promo budgets');
            const data = json.data || {};
            const campaigns = data.campaigns || [];
            const trips = data.trips || [];

            const listEl = document.getElementById('promoList');
            listEl.replaceChildren();
            campaigns.forEach((c) => {
                const row = document.createElement('div');
                row.className = 'p-3 rounded bg-slate-800/70';
                row.textContent = `#${c.id} ${c.campaign_code} (${c.city_code}) · INR ${c.spent_inr}/${c.budget_limit_inr} [${c.status}]`;
                listEl.appendChild(row);
            });
            if (msgEl) msgEl.textContent = `Loaded ${campaigns.length} campaigns and ${trips.length} circuit breaker trips.`;
        } catch (err) {
            if (msgEl) msgEl.textContent = err.message;
        }
    }

    async function submitCampaign(evt) {
        evt.preventDefault();
        const msgEl = document.getElementById('promoStatusMsg');
        const payload = {
            campaign_code: document.getElementById('campaignCode').value.trim(),
            city_code: document.getElementById('cityCode').value.trim(),
            budget_limit_inr: Number(document.getElementById('budgetLimit').value),
        };
        const resp = await fetch(`${API_BASE}/campaigns`, {
            method: 'POST',
            headers: authHeaders(),
            body: JSON.stringify(payload),
        });
        const json = await resp.json();
        if (msgEl) msgEl.textContent = json.message || 'Campaign saved';
        if (resp.ok && json.success) await loadPromoOverview();
    }

    document.addEventListener('DOMContentLoaded', () => {
        const refreshBtn = document.getElementById('refreshPromoBtn');
        const form = document.getElementById('createCampaignForm');
        if (refreshBtn) refreshBtn.addEventListener('click', loadPromoOverview);
        if (form) form.addEventListener('submit', submitCampaign);
        loadPromoOverview();
    });
})();
