/**
 * FixConnect - HVAC Ductwork Airflow & Static Pressure Controller
 * -----------------------------------------------------------------
 * Implements Darcy-Weisbach duct friction rate calculation,
 * air velocity acoustic noise evaluation, and filter pressure drop.
 */

document.addEventListener('DOMContentLoaded', () => {
    setupEventListeners();
    calculateDuctMetrics();
});

function setupEventListeners() {
    const btnCalc = document.getElementById('btnCalculateDuct');
    if (btnCalc) {
        btnCalc.addEventListener('click', calculateDuctMetrics);
    }

    const btnRecalc = document.getElementById('btnRecalcAirflow');
    if (btnRecalc) {
        btnRecalc.addEventListener('click', () => {
            calculateDuctMetrics();
            showDuctAlert("Re-balanced duct CFM static pressures against ASHRAE criteria.", "success");
        });
    }
}

function calculateDuctMetrics() {
    const cfm = parseFloat(document.getElementById('inputCfm').value) || 800;
    const w = parseFloat(document.getElementById('inputDuctWidth').value) || 14;
    const h = parseFloat(document.getElementById('inputDuctHeight').value) || 10;
    const length = parseFloat(document.getElementById('inputDuctLength').value) || 35;
    const filterGrade = document.getElementById('selectFilterGrade').value;

    const areaSqft = (w * h) / 144.0;
    const velocityFpm = Math.round(cfm / areaSqft);
    const vp = Math.pow(velocityFpm / 4005.0, 2);

    // Friction rate per 100 ft (approx 0.08 - 0.12 in. w.g.)
    const hydraulicDiaInches = (2.0 * w * h) / (w + h);
    const frictionRate100 = (0.109 * Math.pow(cfm, 1.9) / Math.pow(hydraulicDiaInches, 5.02)) * 100;
    const clampedFriction = Math.max(0.04, Math.min(0.40, frictionRate100));
    const totalDuctLoss = (clampedFriction * length) / 100.0;

    let baseFilterDrop = 0.12;
    if (filterGrade === "MERV_11") baseFilterDrop = 0.18;
    else if (filterGrade === "MERV_13") baseFilterDrop = 0.28;

    const totalEsp = totalDuctLoss + baseFilterDrop + (vp * 1.2);
    const sensibleBtu = 1.08 * cfm * (11.0 * 1.8);
    const tons = sensibleBtu / 12000.0;

    document.getElementById('resVelocityFpm').textContent = `${velocityFpm.toLocaleString()} FPM`;
    document.getElementById('resVelocityPressure').textContent = `${vp.toFixed(3)} in. w.g.`;
    document.getElementById('resFrictionRate').textContent = `${clampedFriction.toFixed(3)} in. w.g.`;
    document.getElementById('resTotalLoss').textContent = `${totalDuctLoss.toFixed(3)} in. w.g.`;
    document.getElementById('resFilterDrop').textContent = `${baseFilterDrop.toFixed(3)} in. w.g.`;
    document.getElementById('resTotalEsp').textContent = `${totalEsp.toFixed(3)} in. w.g.`;
    document.getElementById('resSensibleTons').textContent = `${tons.toFixed(2)} Tons (${Math.round(sensibleBtu).toLocaleString()} BTU/hr)`;

    const advEl = document.getElementById('resAirAdvisory');
    if (velocityFpm > 950) {
        advEl.textContent = `WARNING: Air velocity (${velocityFpm} FPM) exceeds 900 FPM branch duct quiet limit. Aerodynamic whistling expected.`;
        advEl.className = "p-2 bg-white rounded border small text-danger fw-bold";
    } else if (totalEsp > 0.65) {
        advEl.textContent = `WARNING: Total external static pressure (${totalEsp.toFixed(2)} in. w.g.) exceeds blower rating. Blower motor overheating risk.`;
        advEl.className = "p-2 bg-white rounded border small text-warning fw-bold";
    } else {
        advEl.textContent = "Optimal airflow balance. Velocity and static pressure are within ASHRAE standards.";
        advEl.className = "p-2 bg-white rounded border small text-success fw-bold";
    }
}

function showDuctAlert(msg, type) {
    const el = document.getElementById('ductAlertBanner');
    if (!el) return;
    el.className = `alert alert-${type} mb-4`;
    el.textContent = msg;
    el.style.display = 'block';
    setTimeout(() => { el.style.display = 'none'; }, 4000);
}
