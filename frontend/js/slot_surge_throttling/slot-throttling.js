/**
 * FIXCONNECT - Slot Surge Throttling Controller
 */

(function () {
    'use strict';

    const API_BASE = '/api/slot-throttling';

    function authHeaders() {
        const token = localStorage.getItem('fixconnect_token') || '';
        const headers = { 'Content-Type': 'application/json' };
        if (token) headers['Authorization'] = `Bearer ${token}`;
        return headers;
    }

    async function loadThrottleOverview() {
        const msgEl = document.getElementById('throttleStatusMsg');
        try {
            const resp = await fetch(`${API_BASE}/overview`, { headers: authHeaders() });
            const json = await resp.json();
            if (!resp.ok || !json.success) {
                throw new Error(json.message || 'Failed to load slot throttle status');
            }
            const data = json.data || {};
            const gates = data.gates || [];
            const waitlist = data.waitlist || [];
            const vouchers = data.vouchers || [];

            document.getElementById('gateCount').textContent = String(gates.length);
            document.getElementById('waitlistCount').textContent = String(waitlist.length);
            document.getElementById('voucherCount').textContent = String(vouchers.length);

            const listEl = document.getElementById('throttleList');
            listEl.replaceChildren();
            gates.forEach((g) => {
                const row = document.createElement('div');
                row.className = 'p-3 rounded bg-slate-800/70 flex justify-between items-center';
                row.textContent = `#${g.id} [${g.gate_ref}] ${g.hub_code} (${g.slot_window}) · ${g.booked_count}/${g.max_bookings} [${g.throttle_mode}]`;
                listEl.appendChild(row);
            });
            if (msgEl) msgEl.textContent = `Loaded ${gates.length} gates and ${vouchers.length} reschedule vouchers.`;
        } catch (err) {
            if (msgEl) msgEl.textContent = err.message;
        }
    }

    async function submitGate(evt) {
        evt.preventDefault();
        const msgEl = document.getElementById('throttleStatusMsg');
        const payload = {
            hub_code: document.getElementById('hubCode').value.trim(),
            slot_window: document.getElementById('slotWindow').value.trim(),
            max_bookings: Number(document.getElementById('maxBookings').value),
            booked_count: Number(document.getElementById('bookedCount').value),
        };
        const resp = await fetch(`${API_BASE}/gates`, {
            method: 'POST',
            headers: authHeaders(),
            body: JSON.stringify(payload),
        });
        const json = await resp.json();
        if (msgEl) msgEl.textContent = json.message || 'Gate saved';
        if (resp.ok && json.success) await loadThrottleOverview();
    }

    async function submitAdmit(evt) {
        evt.preventDefault();
        const msgEl = document.getElementById('throttleStatusMsg');
        const payload = {
            gate_id: Number(document.getElementById('gateId').value),
            booking_ref: document.getElementById('bookingRef').value.trim(),
        };
        const resp = await fetch(`${API_BASE}/admit`, {
            method: 'POST',
            headers: authHeaders(),
            body: JSON.stringify(payload),
        });
        const json = await resp.json();
        if (msgEl) msgEl.textContent = json.message || 'Checked admission';
        if (resp.ok && json.success) await loadThrottleOverview();
    }

    document.addEventListener('DOMContentLoaded', () => {
        const refreshBtn = document.getElementById('refreshThrottleBtn');
        const gateForm = document.getElementById('createGateForm');
        const admitForm = document.getElementById('admitSlotForm');
        if (refreshBtn) refreshBtn.addEventListener('click', loadThrottleOverview);
        if (gateForm) gateForm.addEventListener('submit', submitGate);
        if (admitForm) admitForm.addEventListener('submit', submitAdmit);
        loadThrottleOverview();
    });
})();
