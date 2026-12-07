/**
 * FIXCONNECT - Knowledge Base CMS Controller
 */

(function () {
    'use strict';

    const API_BASE = '/api/kb-cms';

    function authHeaders() {
        const token = localStorage.getItem('fixconnect_token') || '';
        const headers = { 'Content-Type': 'application/json' };
        if (token) headers['Authorization'] = `Bearer ${token}`;
        return headers;
    }

    async function loadKbOverview() {
        const msgEl = document.getElementById('kbStatusMsg');
        try {
            const resp = await fetch(`${API_BASE}/overview`, { headers: authHeaders() });
            const json = await resp.json();
            if (!resp.ok || !json.success) throw new Error(json.message || 'Failed to load guides');
            const data = json.data || {};
            const articles = data.articles || [];
            const codes = data.error_codes || [];

            const listEl = document.getElementById('kbList');
            listEl.replaceChildren();
            articles.forEach((a) => {
                const row = document.createElement('div');
                row.className = 'p-3 rounded bg-slate-800/70';
                row.textContent = `[${a.appliance_type}] ${a.title} — Warning: ${a.safety_warning} (${a.helpful_votes} votes)`;
                listEl.appendChild(row);
            });
            codes.forEach((c) => {
                const row = document.createElement('div');
                row.className = 'p-3 rounded bg-slate-800/50';
                row.textContent = `${c.brand_name} ${c.error_code}: ${c.diagnosis_hint}`;
                listEl.appendChild(row);
            });
            if (msgEl) msgEl.textContent = `Loaded ${articles.length} guides and ${codes.length} error codes.`;
        } catch (err) {
            if (msgEl) msgEl.textContent = err.message;
        }
    }

    async function submitLookup(evt) {
        evt.preventDefault();
        const msgEl = document.getElementById('kbStatusMsg');
        const brand = encodeURIComponent(document.getElementById('lookupBrand').value.trim());
        const code = encodeURIComponent(document.getElementById('lookupCode').value.trim());
        const resp = await fetch(`${API_BASE}/lookup?brand_name=${brand}&error_code=${code}`, { headers: authHeaders() });
        const json = await resp.json();
        const rows = json.data || [];
        const listEl = document.getElementById('kbList');
        listEl.replaceChildren();
        rows.forEach((c) => {
            const row = document.createElement('div');
            row.className = 'p-3 rounded bg-emerald-950/50 border border-emerald-900';
            row.textContent = `${c.brand_name} ${c.error_code}: ${c.diagnosis_hint}`;
            listEl.appendChild(row);
        });
        if (msgEl) msgEl.textContent = `Found ${rows.length} matching error code entries.`;
    }

    document.addEventListener('DOMContentLoaded', () => {
        const refreshBtn = document.getElementById('refreshKbBtn');
        const lookupForm = document.getElementById('lookupCodeForm');
        if (refreshBtn) refreshBtn.addEventListener('click', loadKbOverview);
        if (lookupForm) lookupForm.addEventListener('submit', submitLookup);
        loadKbOverview();
    });
})();
