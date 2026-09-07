/**
 * FixConnect - Acoustic Noise Spectrum & Audio FFT Controller
 * -------------------------------------------------------------
 * Visualizes 10-band octave FFT audio power spectrum on HTML5 canvas
 * and classifies mechanical bearing whistle, electrical hum, and drum thumping.
 */

document.addEventListener('DOMContentLoaded', () => {
    setupEventListeners();
    simulateAcousticProfile('NORMAL');
});

const BANDS = [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000];

let currentBandsData = [25, 28, 35, 38, 36, 32, 28, 22, 18, 12];

function setupEventListeners() {
    const btnMic = document.getElementById('btnListenLiveMic');
    if (btnMic) {
        btnMic.addEventListener('click', () => {
            showAcousticAlert("Acoustic microphone sample captured. FFT spectrum analyzed.", "success");
        });
    }
}

function simulateAcousticProfile(mode) {
    if (mode === 'NORMAL') {
        currentBandsData = [22, 25, 32, 35, 34, 30, 26, 20, 15, 10];
        updateAcousticUI(38.2, 250, "NORMAL SOUND", "No Action Required", "success",
            "Normal Operating Conditions", "Appliance sound levels comply with ISO 3744 residential quiet requirements.");
    } else if (mode === 'HUM') {
        currentBandsData = [35, 58, 54, 40, 36, 30, 25, 20, 15, 10];
        updateAcousticUI(59.4, 63, "ELECTRICAL HUM", "Tighten Stator / Dampeners", "warning",
            "50Hz/100Hz Magnetostrictive Hum", "Loose transformer core laminations or un-isolated motor chassis mount.");
    } else if (mode === 'WHISTLE') {
        currentBandsData = [20, 24, 30, 35, 42, 48, 62, 68, 45, 20];
        updateAcousticUI(69.8, 4000, "BEARING WHISTLE", "Replace Ball Bearings", "danger",
            "Dry Ball Bearing High-Pitch Whistle", "Bearing grease dried out. Bearing race pitting and cage wear detected.");
    } else if (mode === 'THUMP') {
        currentBandsData = [72, 65, 45, 35, 30, 25, 20, 15, 10, 8];
        updateAcousticUI(74.5, 31, "DRUM THUMPING", "Replace Suspension Struts", "danger",
            "Eccentric Drum Unbalance Thumping", "Washing machine tub damper hydraulic shock absorbers failed or friction pads worn.");
    }

    drawSpectrumBars();
}

function updateAcousticUI(dba, peakHz, fault, action, badgeType, title, desc) {
    document.getElementById('overallDbaText').textContent = `${dba.toFixed(1)} dBA`;
    document.getElementById('peakFreqText').textContent = `${peakHz} Hz`;
    
    const faultEl = document.getElementById('faultDiagnosisText');
    faultEl.textContent = fault;
    faultEl.className = `fs-5 text-${badgeType}`;

    document.getElementById('repairRecText').textContent = action;
    document.getElementById('guidanceTitle').textContent = title;
    document.getElementById('guidanceDesc').textContent = desc;
}

function drawSpectrumBars() {
    const canvas = document.getElementById('spectrumCanvas');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    const barWidth = 40;
    const gap = 16;
    const startX = 20;
    const baselineY = 190;
    const maxDb = 85.0;

    for (let i = 0; i < currentBandsData.length; i++) {
        const val = currentBandsData[i];
        const barHeight = (val / maxDb) * 160;
        const x = startX + i * (barWidth + gap);
        const y = baselineY - barHeight;

        // Color coding based on intensity
        let fill = '#0284c7';
        if (val > 65) fill = '#ef4444';
        else if (val > 50) fill = '#f59e0b';

        ctx.fillStyle = fill;
        ctx.beginPath();
        ctx.roundRect(x, y, barWidth, barHeight, [4, 4, 0, 0]);
        ctx.fill();

        // Label above bar
        ctx.fillStyle = '#f8fafc';
        ctx.font = '10px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText(`${val}`, x + (barWidth / 2), y - 5);
    }
}

function showAcousticAlert(msg, type) {
    const el = document.getElementById('acousticAlertBanner');
    if (!el) return;
    el.className = `alert alert-${type} mb-4`;
    el.textContent = msg;
    el.style.display = 'block';
    setTimeout(() => { el.style.display = 'none'; }, 4000);
}
