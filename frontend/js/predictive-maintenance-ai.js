/**
 * FixConnect - Predictive Maintenance & Weibull Reliability AI Controller
 * -------------------------------------------------------------------------
 * Computes Weibull probability F(t), renders reliability curves on HTML5 canvas,
 * and tracks ISO 10816 vibration severity bands.
 */

document.addEventListener('DOMContentLoaded', () => {
    initComponentTable();
    setupEventListeners();
    drawWeibullCurve(2.45, 32000, 9500);
});

const WEIBULL_MODELS = {
    ac_inverter_compressor: { name: "AC BLDC Inverter Compressor", code: "AC-COMP-INV", beta: 2.45, eta: 32000, hours: 9500 },
    washing_machine_drum_bearing: { name: "Washing Machine Drum Bearings", code: "WM-BEARING-SS", beta: 2.90, eta: 14000, hours: 11200 },
    refrigerator_compressor: { name: "Refrigerator Hermetic Compressor", code: "REF-COMP-RECIP", beta: 2.60, eta: 45000, hours: 18000 },
    geyser_heating_element: { name: "Geyser Copper Heating Element", code: "GYS-ELEM-CU", beta: 2.20, eta: 11000, hours: 7200 }
};

function initComponentTable() {
    const tbody = document.getElementById('predictiveTableBody');
    if (!tbody) return;

    tbody.innerHTML = Object.keys(WEIBULL_MODELS).map(k => {
        const c = WEIBULL_MODELS[k];
        const fProb = (1.0 - Math.exp(-Math.pow(c.hours / c.eta, c.beta))) * 100;
        const rul = Math.max(0, (c.eta * Math.pow(-Math.log(0.55), 1 / c.beta)) - c.hours);

        let badgeClass = "bg-success";
        if (fProb > 50) badgeClass = "bg-danger";
        else if (fProb > 25) badgeClass = "bg-warning text-dark";

        return `
            <tr>
                <td><code>${c.code}</code></td>
                <td><strong>${escapeHtml(c.name)}</strong></td>
                <td><span class="weibull-curve-badge">β = ${c.beta.toFixed(2)}</span></td>
                <td>${c.eta.toLocaleString()} hrs</td>
                <td>${c.hours.toLocaleString()} hrs</td>
                <td><span class="badge ${badgeClass}">${fProb.toFixed(1)}%</span></td>
                <td><strong>${Math.round(rul).toLocaleString()} hrs</strong></td>
                <td>
                    <button class="btn btn-sm btn-outline-primary" onclick="inspectComponent('${k}')">Diagnose</button>
                </td>
            </tr>
        `;
    }).join('');
}

function setupEventListeners() {
    const btnCalc = document.getElementById('btnCalculateRul');
    if (btnCalc) {
        btnCalc.addEventListener('click', () => {
            const compKey = document.getElementById('calcCompSelect').value;
            const hours = parseFloat(document.getElementById('calcOperatingHours').value) || 1000;
            const vib = parseFloat(document.getElementById('calcVibrationRms').value) || 1.0;
            performEvaluation(compKey, hours, vib);
        });
    }

    const btnScan = document.getElementById('btnRunFleetScan');
    if (btnScan) {
        btnScan.addEventListener('click', () => {
            showPmAlert("Fleet predictive scan completed across 1,420 registered customer appliances. 18 units scheduled for proactive service.", "success");
        });
    }
}

function inspectComponent(key) {
    const c = WEIBULL_MODELS[key];
    if (!c) return;

    document.getElementById('calcCompSelect').value = key;
    document.getElementById('calcOperatingHours').value = c.hours;
    performEvaluation(key, c.hours, 1.25);
}

function performEvaluation(compKey, hours, vib) {
    const model = WEIBULL_MODELS[compKey] || WEIBULL_MODELS.ac_inverter_compressor;
    const fProb = (1.0 - Math.exp(-Math.pow(hours / model.eta, model.beta))) * 100;
    const targetHours = model.eta * Math.pow(-Math.log(0.55), 1.0 / model.beta);
    const rul = Math.max(0, targetHours - hours);

    document.getElementById('resFailProb').textContent = `${fProb.toFixed(1)}%`;
    document.getElementById('resRulHours').textContent = `${Math.round(rul).toLocaleString()} Hours`;

    let vibClass = "CLASS B (Acceptable)";
    let vibBadge = "severity-pill bg-success text-white";
    if (vib > 4.5) {
        vibClass = "CLASS D (Unacceptable)";
        vibBadge = "severity-pill bg-danger text-white";
    } else if (vib > 1.8) {
        vibClass = "CLASS C (Unsatisfactory)";
        vibBadge = "severity-pill bg-warning text-dark";
    } else if (vib < 0.71) {
        vibClass = "CLASS A (Excellent)";
        vibBadge = "severity-pill bg-primary text-white";
    }

    const vibEl = document.getElementById('resVibClass');
    vibEl.textContent = vibClass;
    vibEl.className = vibBadge;

    const actionEl = document.getElementById('resActionText');
    if (fProb > 60 || vib > 4.5) {
        actionEl.textContent = "CRITICAL: Urgent pre-emptive part replacement required before field catastrophic seizure.";
        actionEl.className = "small text-danger fw-bold mb-0 border-top pt-2";
    } else if (fProb > 30 || vib > 1.8) {
        actionEl.textContent = "CAUTION: Accelerated wear detected. Recommend dispatching inspection within 30 days.";
        actionEl.className = "small text-warning fw-bold mb-0 border-top pt-2";
    } else {
        actionEl.textContent = "OPTIMAL: Operating within normal useful life cycle. Maintain routine quarterly servicing.";
        actionEl.className = "small text-success mb-0 border-top pt-2";
    }

    drawWeibullCurve(model.beta, model.eta, hours);
}

function drawWeibullCurve(beta, eta, currentHours) {
    const canvas = document.getElementById('weibullCanvas');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Draw axes
    ctx.strokeStyle = '#334155';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(40, 20);
    ctx.lineTo(40, 150);
    ctx.lineTo(420, 150);
    ctx.stroke();

    // Plot Weibull Cumulative Failure Probability F(t)
    ctx.strokeStyle = '#38bdf8';
    ctx.lineWidth = 2.5;
    ctx.beginPath();

    const maxT = eta * 1.5;
    for (let x = 40; x <= 420; x++) {
        const t = ((x - 40) / 380.0) * maxT;
        const f = 1.0 - Math.exp(-Math.pow(t / eta, beta));
        const y = 150 - (f * 125);
        if (x === 40) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
    }
    ctx.stroke();

    // Mark current operating point
    const curX = 40 + ((currentHours / maxT) * 380.0);
    const curF = 1.0 - Math.exp(-Math.pow(currentHours / eta, beta));
    const curY = 150 - (curF * 125);

    if (curX <= 420) {
        ctx.fillStyle = '#ef4444';
        ctx.beginPath();
        ctx.arc(curX, curY, 6, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = '#f8fafc';
        ctx.font = '11px sans-serif';
        ctx.fillText(`${(curF * 100).toFixed(0)}%`, curX + 8, curY - 5);
    }
}

function showPmAlert(msg, type) {
    const el = document.getElementById('pmActionAlert');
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
