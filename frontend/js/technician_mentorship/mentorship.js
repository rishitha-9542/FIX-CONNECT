/**
 * FIXCONNECT - Technician Mentorship Controller
 */

(function () {
    'use strict';

    const API_BASE = '/api/mentorship';

    function authHeaders() {
        const token = localStorage.getItem('fixconnect_token') || '';
        const headers = { 'Content-Type': 'application/json' };
        if (token) headers['Authorization'] = `Bearer ${token}`;
        return headers;
    }

    async function loadMentorshipOverview() {
        const msgEl = document.getElementById('mentorshipStatusMsg');
        try {
            const resp = await fetch(`${API_BASE}/overview`, { headers: authHeaders() });
            const json = await resp.json();
            if (!resp.ok || !json.success) {
                throw new Error(json.message || 'Failed to load mentorship data');
            }
            const data = json.data || {};
            const pairings = data.pairings || [];
            const sessions = data.sessions || [];
            const stipends = data.stipends || [];
            const totalStipend = stipends.reduce((acc, s) => acc + Number(s.stipend_inr || 0), 0);

            document.getElementById('pairingCount').textContent = String(pairings.length);
            document.getElementById('sessionCount').textContent = String(sessions.length);
            document.getElementById('stipendTotal').textContent = `INR ${totalStipend.toFixed(0)}`;

            const listEl = document.getElementById('mentorshipList');
            listEl.replaceChildren();
            pairings.forEach((p) => {
                const row = document.createElement('div');
                row.className = 'p-3 rounded bg-slate-800/70 flex justify-between items-center';
                row.textContent = `#${p.id} [${p.pairing_ref}] Mentor #${p.mentor_tech_id} -> Apprentice #${p.apprentice_tech_id} · ${p.appliance_track} (${p.completed_sessions}/${p.target_sessions}) [${p.status}]`;
                listEl.appendChild(row);
            });
            if (msgEl) msgEl.textContent = `Loaded ${pairings.length} pairings and ${stipends.length} stipend entries.`;
        } catch (err) {
            if (msgEl) msgEl.textContent = err.message;
        }
    }

    async function submitPairing(evt) {
        evt.preventDefault();
        const msgEl = document.getElementById('mentorshipStatusMsg');
        const payload = {
            mentor_tech_id: Number(document.getElementById('mentorId').value),
            apprentice_tech_id: Number(document.getElementById('apprenticeId').value),
            appliance_track: document.getElementById('applianceTrack').value,
            target_sessions: Number(document.getElementById('targetSessions').value),
        };
        const resp = await fetch(`${API_BASE}/pairings`, {
            method: 'POST',
            headers: authHeaders(),
            body: JSON.stringify(payload),
        });
        const json = await resp.json();
        if (msgEl) msgEl.textContent = json.message || 'Pairing updated';
        if (resp.ok && json.success) await loadMentorshipOverview();
    }

    async function submitSession(evt) {
        evt.preventDefault();
        const msgEl = document.getElementById('mentorshipStatusMsg');
        const payload = {
            pairing_id: Number(document.getElementById('pairingId').value),
            booking_ref: document.getElementById('bookingRef').value.trim(),
            mentor_score: Number(document.getElementById('mentorScore').value),
            safety_passed: document.getElementById('safetyPassed').checked,
        };
        const resp = await fetch(`${API_BASE}/sessions`, {
            method: 'POST',
            headers: authHeaders(),
            body: JSON.stringify(payload),
        });
        const json = await resp.json();
        if (msgEl) msgEl.textContent = json.message || 'Session updated';
        if (resp.ok && json.success) await loadMentorshipOverview();
    }

    document.addEventListener('DOMContentLoaded', () => {
        const refreshBtn = document.getElementById('refreshMentorshipBtn');
        const pForm = document.getElementById('createPairingForm');
        const sForm = document.getElementById('logSessionForm');
        if (refreshBtn) refreshBtn.addEventListener('click', loadMentorshipOverview);
        if (pForm) pForm.addEventListener('submit', submitPairing);
        if (sForm) sForm.addEventListener('submit', submitSession);
        loadMentorshipOverview();
    });
})();
