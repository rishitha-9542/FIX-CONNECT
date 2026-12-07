/**
 * FIXCONNECT - GST & TDS Challans Controller
 */

(function () {
    'use strict';

    const API_BASE = '/api/tds-challans';

    function authHeaders() {
        const token = localStorage.getItem('fixconnect_token') || '';
        const headers = { 'Content-Type': 'application/json' };
        if (token) headers['Authorization'] = `Bearer ${token}`;
        return headers;
    }

    async function loadTdsOverview() {
        const msgEl = document.getElementById('tdsStatusMsg');
        try {
            const resp = await fetch(`${API_BASE}/overview`, { headers: authHeaders() });
            const json = await resp.json();
            if (!resp.ok || !json.success) {
                throw new Error(json.message || 'Failed to load TDS challans');
            }
            const data = json.data || {};
            const batches = data.batches || [];
            const certs = data.certificates || [];
            const totalTds = batches.reduce((acc, b) => acc + Number(b.total_deducted_inr || 0), 0);

            document.getElementById('batchCount').textContent = String(batches.length);
            document.getElementById('certCount').textContent = String(certs.length);
            document.getElementById('tdsTotal').textContent = `INR ${totalTds.toFixed(0)}`;

            const listEl = document.getElementById('tdsList');
            listEl.replaceChildren();
            batches.forEach((b) => {
                const row = document.createElement('div');
                row.className = 'p-3 rounded bg-slate-800/70 flex justify-between items-center';
                row.textContent = `#${b.id} [${b.batch_ref}] ${b.fiscal_period} · Sec ${b.section_code} · INR ${b.total_deducted_inr} [${b.status}]`;
                listEl.appendChild(row);
            });
            if (msgEl) msgEl.textContent = `Loaded ${batches.length} challan batches and ${certs.length} Form-16A certs.`;
        } catch (err) {
            if (msgEl) msgEl.textContent = err.message;
        }
    }

    async function submitBatch(evt) {
        evt.preventDefault();
        const msgEl = document.getElementById('tdsStatusMsg');
        const payload = {
            fiscal_period: document.getElementById('fiscalPeriod').value.trim(),
            section_code: document.getElementById('sectionCode').value,
            technician_id: Number(document.getElementById('techId').value),
            gross_payout_inr: Number(document.getElementById('grossPayout').value),
            tds_rate_pct: Number(document.getElementById('tdsRate').value),
        };
        const resp = await fetch(`${API_BASE}/batches`, {
            method: 'POST',
            headers: authHeaders(),
            body: JSON.stringify(payload),
        });
        const json = await resp.json();
        if (msgEl) msgEl.textContent = json.message || 'Batch updated';
        if (resp.ok && json.success) await loadTdsOverview();
    }

    async function submitDeposit(evt) {
        evt.preventDefault();
        const msgEl = document.getElementById('tdsStatusMsg');
        const batchId = Number(document.getElementById('depositBatchId').value);
        const payload = {
            bsr_code: document.getElementById('bsrCode').value.trim(),
            challan_cin: document.getElementById('challanCin').value.trim(),
        };
        const resp = await fetch(`${API_BASE}/batches/${batchId}/deposit`, {
            method: 'POST',
            headers: authHeaders(),
            body: JSON.stringify(payload),
        });
        const json = await resp.json();
        if (msgEl) msgEl.textContent = json.message || 'Challan updated';
        if (resp.ok && json.success) await loadTdsOverview();
    }

    document.addEventListener('DOMContentLoaded', () => {
        const refreshBtn = document.getElementById('refreshTdsBtn');
        const batchForm = document.getElementById('createTdsBatchForm');
        const depForm = document.getElementById('depositChallanForm');
        if (refreshBtn) refreshBtn.addEventListener('click', loadTdsOverview);
        if (batchForm) batchForm.addEventListener('submit', submitBatch);
        if (depForm) depForm.addEventListener('submit', submitDeposit);
        loadTdsOverview();
    });
})();
