/**
 * FixConnect - Statutory Tax Withholding & TDS Section 194C Manager
 * ------------------------------------------------------------------
 * Client-side management module for Indian Income Tax Act compliance,
 * Section 194C rate calculator, and Form 16A TDS certificate generator.
 */

document.addEventListener('DOMContentLoaded', () => {
    initContractorTable();
    setupEventListeners();
});

const CONTRACTORS_STORE = [
    {
        id: 101,
        name: "K. Satyanarayana",
        pan: "ABCPS1234F",
        entity: "INDIVIDUAL",
        cumulativeGross: 85000,
        cumulativeTds: 850,
        rate: "1.0%",
        thresholdStatus: "Approaching Threshold"
    },
    {
        id: 102,
        name: "B. Venkateswara Rao",
        pan: "BPKPR5678G",
        entity: "INDIVIDUAL",
        cumulativeGross: 125000,
        cumulativeTds: 1250,
        rate: "1.0%",
        thresholdStatus: "Exceeded (TDS Mandatory)"
    },
    {
        id: 103,
        name: "Durga Aircon Engineering Solutions",
        pan: "AAAFD9988C",
        entity: "COMPANY",
        cumulativeGross: 240000,
        cumulativeTds: 4800,
        rate: "2.0%",
        thresholdStatus: "Corporate 2% Active"
    }
];

function initContractorTable() {
    const tbody = document.getElementById('contractorTaxTableBody');
    if (!tbody) return;

    tbody.innerHTML = CONTRACTORS_STORE.map(c => `
        <tr>
            <td><span class="code-pill">#${c.id}</span></td>
            <td><strong>${escapeHtml(c.name)}</strong></td>
            <td><code>${escapeHtml(c.pan)}</code></td>
            <td><span class="badge ${c.entity === 'COMPANY' ? 'bg-info' : 'bg-secondary'}">${escapeHtml(c.entity)}</span></td>
            <td>₹${c.cumulativeGross.toLocaleString('en-IN')}</td>
            <td>₹${c.cumulativeTds.toLocaleString('en-IN')}</td>
            <td><strong class="text-primary">${c.rate}</strong></td>
            <td>
                <button class="btn btn-sm btn-outline-primary" onclick="loadForm16A(${c.id})">Form 16A</button>
            </td>
        </tr>
    `).join('');
}

function setupEventListeners() {
    const btnCalc = document.getElementById('btnCalculateTds');
    if (btnCalc) {
        btnCalc.addEventListener('click', performTdsCalculation);
    }

    const btnExport = document.getElementById('btnExportTdsQuarterly');
    if (btnExport) {
        btnExport.addEventListener('click', () => {
            showAlert('taxActionAlert', 'Form 26Q quarterly TDS return file generated successfully for NSDL upload.', 'success');
        });
    }
}

function performTdsCalculation() {
    const techId = parseInt(document.getElementById('calcTechSelect').value, 10);
    const gross = parseFloat(document.getElementById('calcGrossAmount').value) || 0;
    const contractor = CONTRACTORS_STORE.find(c => c.id === techId);

    if (!contractor) return;

    let rate = 1.0;
    let sec = "194C_IND";

    if (contractor.entity === "COMPANY") {
        rate = 2.0;
        sec = "194C_CO";
    }

    // Check thresholds: Single contract > 30,000 OR cumulative > 100,000
    const projectedCumulative = contractor.cumulativeGross + gross;
    let applicableRate = rate;

    if (gross < 30000 && projectedCumulative < 100000) {
        applicableRate = 0.0;
        sec = "194C_EXEMPT_BELOW_THRESHOLD";
    }

    const tdsDeducted = Math.round((gross * applicableRate) / 100);
    const netPaid = gross - tdsDeducted;

    document.getElementById('calcApplicableRate').textContent = `${applicableRate.toFixed(1)}%`;
    document.getElementById('calcTdsDeducted').textContent = `₹${tdsDeducted.toLocaleString('en-IN')}`;
    document.getElementById('calcNetPaid').textContent = `₹${netPaid.toLocaleString('en-IN')}`;
    document.getElementById('calcSectionCode').textContent = sec;

    const resBox = document.getElementById('calcResultContainer');
    if (resBox) {
        resBox.style.display = 'block';
    }
}

function loadForm16A(techId) {
    const c = CONTRACTORS_STORE.find(x => x.id === techId);
    if (!c) return;

    document.getElementById('f16DeducteeName').textContent = c.name;
    document.getElementById('f16DeducteePan').textContent = c.pan;
    showAlert('taxActionAlert', `Loaded Form 16A certificate preview for ${c.name}.`, 'info');
}

function showAlert(elementId, msg, type) {
    const el = document.getElementById(elementId);
    if (!el) return;
    el.className = `alert alert-${type} mb-4`;
    el.textContent = msg;
    el.style.display = 'block';
    setTimeout(() => { el.style.display = 'none'; }, 4000);
}

function escapeHtml(str) {
    if (!str) return '';
    return String(str).replace(/[&<>"']/g, m => ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    })[m]);
}
