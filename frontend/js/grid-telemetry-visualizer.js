/**
 * FixConnect - APCPDCL Substation Grid Telemetry Visualizer
 * -----------------------------------------------------------
 * Real-time canvas oscilloscope renderer and feeder monitor
 * for Vijayawada electrical distribution corridors.
 */

document.addEventListener('DOMContentLoaded', () => {
    initGridFeeders();
    setupControls();
    startWaveformLoop();
});

const FEEDERS_DATA = [
    { id: "FDR-GUN-01", name: "Gunadala Mary Matha Express", sub: "Gunadala 33/11kV", v: 231.2, load: 142.5, pf: 0.96, status: "OPTIMAL" },
    { id: "FDR-GUN-02", name: "Gunadala Ring Road Commercial", sub: "Gunadala 33/11kV", v: 228.4, load: 195.0, pf: 0.95, status: "OPTIMAL" },
    { id: "FDR-ATN-01", name: "Auto Nagar Industrial Gate 1", sub: "Auto Nagar 33/11kV", v: 234.0, load: 280.0, pf: 0.98, status: "OPTIMAL" },
    { id: "FDR-GVP-01", name: "Governorpet Textile Market", sub: "Governorpet 33/11kV", v: 226.5, load: 240.0, pf: 0.94, status: "OPTIMAL" },
    { id: "FDR-BNC-01", name: "Benz Circle Bandar Road Corridor", sub: "Benz Circle 33/11kV", v: 230.1, load: 290.0, pf: 0.97, status: "OPTIMAL" },
    { id: "FDR-ONT-01", name: "One Town Kanaka Durga Ghat", sub: "One Town 33/11kV", v: 232.8, load: 155.0, pf: 0.95, status: "OPTIMAL" }
];

let isSurgeActive = false;

function initGridFeeders() {
    renderFeedersList();
}

function renderFeedersList() {
    const container = document.getElementById('feedersListContainer');
    if (!container) return;

    container.innerHTML = FEEDERS_DATA.map(f => {
        let nodeClass = "feeder-node";
        let badgeClass = "bg-success";
        if (f.status === "SEVERE_SURGE") {
            nodeClass += " surge";
            badgeClass = "bg-danger";
        } else if (f.status === "SEVERE_SAG" || f.status === "MILD_SAG") {
            nodeClass += " sag";
            badgeClass = "bg-warning text-dark";
        } else if (f.status === "TOTAL_OUTAGE") {
            nodeClass += " outage";
            badgeClass = "bg-secondary";
        }

        return `
            <div class="${nodeClass}">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <strong class="d-block text-dark">${escapeHtml(f.name)}</strong>
                        <span class="small text-muted">${escapeHtml(f.sub)} | Load: ${f.load.toFixed(1)}A | PF: ${f.pf.toFixed(2)}</span>
                    </div>
                    <div class="text-end">
                        <span class="voltage-gauge d-block ${f.status === 'SEVERE_SURGE' ? 'text-danger' : 'text-primary'}">${f.v.toFixed(1)}V</span>
                        <span class="badge ${badgeClass}">${f.status}</span>
                    </div>
                </div>
            </div>
        `;
    }).join('');
}

function setupControls() {
    const btnSurge = document.getElementById('btnSimulateSurge');
    const btnReset = document.getElementById('btnResetGrid');

    if (btnSurge) {
        btnSurge.addEventListener('click', () => {
            isSurgeActive = true;
            FEEDERS_DATA[0].v = 276.4;
            FEEDERS_DATA[0].status = "SEVERE_SURGE";
            document.getElementById('voltageRPhase').textContent = "276.4V";
            document.getElementById('voltageRPhase').className = "text-danger";
            document.getElementById('overallHealthScore').textContent = "64.2%";
            document.getElementById('overallHealthScore').className = "fs-5 text-danger";
            
            updateApplianceAdvisory("SEVERE_SURGE", 276.4);
            renderFeedersList();
            showGridAlert("Grid alert: Severe voltage surge (276.4V) on FDR-GUN-01 Gunadala. Immediate mains isolation advised.", "danger");
        });
    }

    if (btnReset) {
        btnReset.addEventListener('click', () => {
            isSurgeActive = false;
            FEEDERS_DATA[0].v = 231.2;
            FEEDERS_DATA[0].status = "OPTIMAL";
            document.getElementById('voltageRPhase').textContent = "231.2V";
            document.getElementById('voltageRPhase').className = "text-success";
            document.getElementById('overallHealthScore').textContent = "98.4%";
            document.getElementById('overallHealthScore').className = "fs-5 text-success";

            updateApplianceAdvisory("OPTIMAL", 231.2);
            renderFeedersList();
            showGridAlert("APCPDCL SCADA Grid restored to nominal 230V balanced state.", "success");
        });
    }
}

function updateApplianceAdvisory(status, voltage) {
    const box = document.getElementById('applianceAdvisoryBox');
    if (!box) return;

    if (status === "SEVERE_SURGE") {
        box.innerHTML = `
            <div class="d-flex align-items-center gap-2 mb-2">
                <span class="badge bg-danger">ISOLATE MAINS IMMEDIATE</span>
                <span class="fw-bold small text-danger">Severe Surge (${voltage.toFixed(1)}V)</span>
            </div>
            <p class="small text-danger mb-0">
                <strong>Varistor / PCB Hazard:</strong> Line voltage exceeds 260V varistor breakdown rating. All inverter ACs, microwave magnetrons, and washing machine PCBs should be physically unplugged.
            </p>
        `;
    } else {
        box.innerHTML = `
            <div class="d-flex align-items-center gap-2 mb-2">
                <span class="badge bg-success">NORMAL OPERATION</span>
                <span class="fw-bold small text-dark">Grid Health Optimal</span>
            </div>
            <p class="small text-muted mb-0">
                Single-phase voltage is within safe limits (215V - 245V). Inverter compressors, motor run capacitors, and SMPS power supplies operate without surge danger.
            </p>
        `;
    }
}

let phaseAngle = 0;
function startWaveformLoop() {
    const canvas = document.getElementById('gridWaveformCanvas');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');

    function render() {
        ctx.clearRect(0, 0, canvas.width, canvas.height);

        // Draw grid lines
        ctx.strokeStyle = '#334155';
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(0, canvas.height / 2);
        ctx.lineTo(canvas.width, canvas.height / 2);
        ctx.stroke();

        const amplitude = isSurgeActive ? 85 : 60;
        const color = isSurgeActive ? '#ef4444' : '#10b981';

        // Draw Sine Wave
        ctx.strokeStyle = color;
        ctx.lineWidth = 2.5;
        ctx.beginPath();
        for (let x = 0; x < canvas.width; x++) {
            const rad = (x / 25.0) + phaseAngle;
            const y = (canvas.height / 2) + Math.sin(rad) * amplitude;
            if (x === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
        }
        ctx.stroke();

        phaseAngle += 0.08;
        requestAnimationFrame(render);
    }
    render();
}

function showGridAlert(msg, type) {
    const el = document.getElementById('gridAlertBanner');
    if (!el) return;
    el.className = `alert alert-${type} mb-4`;
    el.textContent = msg;
    el.style.display = 'block';
    setTimeout(() => { el.style.display = 'none'; }, 5000);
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
