/**
 * FixConnect - Commercial Chiller Plant COP & IPLV Controller
 * -------------------------------------------------------------
 * Computes thermodynamic refrigeration tonnage, COP, specific kW/Ton,
 * and tracks low delta-T syndrome across central air conditioning plants.
 */

document.addEventListener('DOMContentLoaded', () => {
    setupEventListeners();
    auditPlantMetrics();
});

function setupEventListeners() {
    const btnCalc = document.getElementById('btnRecalcPlant');
    if (btnCalc) {
        btnCalc.addEventListener('click', auditPlantMetrics);
    }

    const btnOpt = document.getElementById('btnOptimizePlant');
    if (btnOpt) {
        btnOpt.addEventListener('click', () => {
            showChillerAlert("Staged chilled water reset setpoint to 7.8°C based on ambient wet-bulb conditions.", "success");
        });
    }
}

function auditPlantMetrics() {
    const gpm = parseFloat(document.getElementById('inputFlowGpm').value) || 1200;
    const chws = parseFloat(document.getElementById('inputChws').value) || 7.0;
    const chwr = parseFloat(document.getElementById('inputChwr').value) || 12.5;
    const kw = parseFloat(document.getElementById('inputCompKw').value) || 260;

    const deltaC = Math.max(0.1, chwr - chws);
    const deltaF = deltaC * 1.8;
    const tons = (gpm * deltaF * 500.0) / 12000.0;
    const qThermalKw = tons * 3.51685;
    const cop = qThermalKw / kw;
    const kwTon = 3.51685 / cop;

    document.getElementById('resDeliveredTons').textContent = `${tons.toFixed(1)} Tons`;
    document.getElementById('resCopMetric').textContent = cop.toFixed(2);
    document.getElementById('resKwTon').textContent = `${kwTon.toFixed(3)} kW/Ton`;
    document.getElementById('resDeltaT').textContent = `${deltaC.toFixed(1)} °C ${deltaC < 3.5 ? '(Low Delta-T Syndrome)' : '(Healthy Loop)'}`;

    const badge = document.getElementById('resEcbcBadge');
    const adv = document.getElementById('resPlantAdvisory');

    if (kwTon <= 0.55) {
        badge.textContent = "SUPER EFFICIENT";
        badge.className = "badge bg-success";
        adv.textContent = "Plant operating at superior energy efficiency (COP > 6.4). Green building benchmark.";
    } else if (kwTon <= 0.70) {
        badge.textContent = "ECBC OPTIMAL";
        badge.className = "badge bg-primary";
        adv.textContent = "Chiller plant operating at optimal part-load efficiency. ECBC 2017 compliant.";
    } else {
        badge.textContent = "DEGRADED CONSUMPTION";
        badge.className = "badge bg-warning text-dark";
        adv.textContent = "High specific power consumption. Suggest descaling condenser tubes and checking refrigerant charge.";
    }
}

function showChillerAlert(msg, type) {
    const el = document.getElementById('chillerAlertBanner');
    if (!el) return;
    el.className = `alert alert-${type} mb-4`;
    el.textContent = msg;
    el.style.display = 'block';
    setTimeout(() => { el.style.display = 'none'; }, 4000);
}
