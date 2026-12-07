/**
 * FIXCONNECT - Digital Warranty Cards Controller
 */

(function () {
    'use strict';

    const API_BASE = '/api/warranty-cards';

    function authHeaders() {
        const token = localStorage.getItem('fixconnect_token') || '';
        const headers = { 'Content-Type': 'application/json' };
        if (token) headers['Authorization'] = `Bearer ${token}`;
        return headers;
    }

    async function loadWarrantyOverview() {
        const msgEl = document.getElementById('warrantyStatusMsg');
        try {
            const resp = await fetch(`${API_BASE}/overview`, { headers: authHeaders() });
            const json = await resp.json();
            if (!resp.ok || !json.success) {
                throw new Error(json.message || 'Failed to load warranty cards');
            }
            const data = json.data || {};
            const cards = data.cards || [];
            const transfers = data.transfers || [];
            const checks = data.preclaim_checks || [];

            document.getElementById('cardCount').textContent = String(cards.length);
            document.getElementById('transferCount').textContent = String(transfers.length);
            document.getElementById('checkCount').textContent = String(checks.length);

            const listEl = document.getElementById('warrantyList');
            listEl.replaceChildren();
            cards.forEach((c) => {
                const row = document.createElement('div');
                row.className = 'p-3 rounded bg-slate-800/70 flex justify-between items-center';
                row.textContent = `#${c.id} [${c.card_ref}] ${c.serial_number} (${c.appliance_type}) · QR ${c.qr_token} [${c.status}]`;
                listEl.appendChild(row);
            });
            if (msgEl) msgEl.textContent = `Loaded ${cards.length} passcards and ${checks.length} pre-claim checks.`;
        } catch (err) {
            if (msgEl) msgEl.textContent = err.message;
        }
    }

    async function submitIssue(evt) {
        evt.preventDefault();
        const msgEl = document.getElementById('warrantyStatusMsg');
        const payload = {
            serial_number: document.getElementById('serialNumber').value.trim(),
            appliance_type: document.getElementById('applianceType').value.trim(),
            owner_user_id: Number(document.getElementById('ownerUserId').value),
            coverage_months: Number(document.getElementById('coverageMonths').value),
        };
        const resp = await fetch(`${API_BASE}/cards`, {
            method: 'POST',
            headers: authHeaders(),
            body: JSON.stringify(payload),
        });
        const json = await resp.json();
        if (msgEl) msgEl.textContent = json.message || 'Passcard updated';
        if (resp.ok && json.success) await loadWarrantyOverview();
    }

    async function submitPreclaim(evt) {
        evt.preventDefault();
        const msgEl = document.getElementById('warrantyStatusMsg');
        const cardId = Number(document.getElementById('preclaimCardId').value);
        const payload = { booking_ref: document.getElementById('bookingRef').value.trim() };
        const resp = await fetch(`${API_BASE}/cards/${cardId}/preclaim`, {
            method: 'POST',
            headers: authHeaders(),
            body: JSON.stringify(payload),
        });
        const json = await resp.json();
        if (msgEl) msgEl.textContent = json.message || 'Check completed';
        if (resp.ok && json.success) await loadWarrantyOverview();
    }

    document.addEventListener('DOMContentLoaded', () => {
        const refreshBtn = document.getElementById('refreshWarrantyBtn');
        const issueForm = document.getElementById('issueCardForm');
        const preForm = document.getElementById('preclaimForm');
        if (refreshBtn) refreshBtn.addEventListener('click', loadWarrantyOverview);
        if (issueForm) issueForm.addEventListener('submit', submitIssue);
        if (preForm) preForm.addEventListener('submit', submitPreclaim);
        loadWarrantyOverview();
    });
})();
