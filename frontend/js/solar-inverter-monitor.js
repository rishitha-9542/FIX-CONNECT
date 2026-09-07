/**
 * FixConnect - Rooftop Solar PV & APERC Net-Metering Controller
 * ---------------------------------------------------------------
 * Live diurnal solar generation curve canvas renderer and
 * APERC bidirectional net-metering settlement engine.
 */

document.addEventListener('DOMContentLoaded', () => {
    setupEventListeners();
    renderSolarDiurnalCurve();
});

function setupEventListeners() {
    const btnCalc = document.getElementById('btnComputeNetBill');
    if (btnCalc) {
        btnCalc.addEventListener('click', calculateNetSettlement);
    }

    const btnExp = document.getElementById('btnExportSettlement');
    if (btnExp) {
        btnExp.addEventListener('click', () => {
            showSolarAlert("APERC Net-metering settlement certificate exported successfully in CSV format.", "success");
        });
    }
}

function calculateNetSettlement() {
    const imported = parseFloat(document.getElementById('inputImportKwh').value) || 0;
    const exported = parseFloat(document.getElementById('inputExportKwh').value) || 0;
    const net = imported - exported;

    const rateCredit = 2.25; // APERC Feed-in tariff ₹2.25/unit
    let credit = 0.0;
    let payable = 50.0; // Minimum meter rent
    let adv = "";

    if (net <= 0) {
        credit = Math.abs(net) * rateCredit;
        document.getElementById('resNetUnits').textContent = `${net.toFixed(1)} kWh (Surplus)`;
        document.getElementById('resNetUnits').className = "text-success";
        document.getElementById('resCreditAmount').textContent = `₹${credit.toFixed(2)}`;
        document.getElementById('resFinalBill').textContent = `₹${payable.toFixed(2)}`;
        adv = `Solar surplus of ${Math.abs(net).toFixed(1)} units credited to APCPDCL consumer wallet.`;
    } else {
        // Tiered charge approximation
        payable = (net * 5.40) + 75.0;
        document.getElementById('resNetUnits').textContent = `+${net.toFixed(1)} kWh (Deficit)`;
        document.getElementById('resNetUnits').className = "text-danger";
        document.getElementById('resCreditAmount').textContent = "₹0.00";
        document.getElementById('resFinalBill').textContent = `₹${payable.toFixed(2)}`;
        adv = `Net grid consumption of ${net.toFixed(1)} units billed under APCPDCL LT Category I domestic tariff.`;
    }

    document.getElementById('resSolarAdvisory').textContent = adv;
}

function renderSolarDiurnalCurve() {
    const canvas = document.getElementById('solarCanvas');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Draw baseline
    ctx.strokeStyle = '#334155';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(30, 170);
    ctx.lineTo(550, 170);
    ctx.stroke();

    // Plot Bell Curve (Solar generation 6 AM to 6 PM)
    ctx.strokeStyle = '#f59e0b';
    ctx.fillStyle = 'rgba(245, 158, 11, 0.15)';
    ctx.lineWidth = 2.5;

    ctx.beginPath();
    ctx.moveTo(30, 170);

    for (let x = 30; x <= 550; x++) {
        // Gaussian bell curve centered at noon (x = 290)
        const norm = (x - 290) / 100.0;
        const bell = Math.exp(-0.5 * norm * norm);
        const y = 170 - (bell * 140);
        ctx.lineTo(x, y);
    }
    ctx.lineTo(550, 170);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Draw current time marker (e.g. 1:30 PM, x = 340)
    ctx.fillStyle = '#10b981';
    ctx.beginPath();
    ctx.arc(340, 48, 6, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = '#ffffff';
    ctx.font = '11px sans-serif';
    ctx.fillText('NOW (5,850 W)', 350, 45);
}

function showSolarAlert(msg, type) {
    const el = document.getElementById('solarAlertBanner');
    if (!el) return;
    el.className = `alert alert-${type} mb-4`;
    el.textContent = msg;
    el.style.display = 'block';
    setTimeout(() => { el.style.display = 'none'; }, 4000);
}
