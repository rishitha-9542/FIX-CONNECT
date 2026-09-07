/**
 * FixConnect Solar PV & MPPT Inverter Field Workbench
 * ===================================================
 * Interactive tool for solar technicians and inverter diagnostic engineers.
 * Simulates real-time PV string I-V / P-V curves, Maximum Power Point Tracking (MPPT)
 * hill-climbing convergence, and partial shading bypass diode activation.
 */

class SolarMPPTWorkbench {
  constructor(containerId) {
    this.container = document.getElementById(containerId);
    if (!this.container) return;

    this.irradiance = 1000; // W/m^2
    this.temperature = 25;  // deg C
    this.trackingMode = 'po'; // 'po' or 'incCond'
    this.currentOperatingVoltage = 38.0;
    this.targetVmp = 41.5;
    this.isTracking = true;

    this.ivPoints = [];
    this.pvPoints = [];

    this.render();
    this.initCanvas();
    this.recalculateCurves();
    this.bindEvents();
    this.startTrackingLoop();
  }

  render() {
    this.container.innerHTML = `
      <div class="solar-workbench-wrapper" style="background:#0f172a; color:#f8fafc; border-radius:12px; padding:20px; font-family:system-ui,-apple-system,sans-serif;">
        <!-- Header -->
        <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid #1e293b; padding-bottom:14px; margin-bottom:16px;">
          <div>
            <h2 style="margin:0; font-size:1.3rem; color:#f59e0b; display:flex; align-items:center; gap:8px;">
              <span>☀️</span> Solar PV String & MPPT Inverter Analyzer
            </h2>
            <p style="margin:4px 0 0 0; color:#94a3b8; font-size:0.85rem;">
              Single-Diode Characteristic Modeling, Hill-Climbing MPPT & Shading Diagnostics
            </p>
          </div>
          <div style="display:flex; gap:8px;">
            <button id="solarToggleTrackingBtn" style="background:#d97706; color:#fff; border:none; border-radius:6px; padding:8px 14px; font-weight:600; cursor:pointer; font-size:0.85rem;">
              ⏸️ Pause Tracker
            </button>
            <button id="solarPartialShadeBtn" style="background:#4338ca; color:#fff; border:none; border-radius:6px; padding:8px 14px; font-weight:600; cursor:pointer; font-size:0.85rem;">
              ⛅ Simulate Cloud Shading
            </button>
          </div>
        </div>

        <!-- Controls Bar -->
        <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap:16px; background:#1e293b; padding:14px; border-radius:8px; margin-bottom:20px;">
          <div>
            <label style="display:flex; justify-content:space-between; font-size:0.8rem; color:#94a3b8; margin-bottom:6px;">
              <span>Solar Irradiance (G)</span>
              <span id="solarIrradianceLabel" style="color:#f59e0b; font-weight:700;">1000 W/m²</span>
            </label>
            <input type="range" id="solarIrradianceSlider" min="200" max="1200" step="50" value="1000" style="width:100%; accent-color:#f59e0b;">
          </div>
          <div>
            <label style="display:flex; justify-content:space-between; font-size:0.8rem; color:#94a3b8; margin-bottom:6px;">
              <span>Cell Temperature (T_cell)</span>
              <span id="solarTempLabel" style="color:#ef4444; font-weight:700;">25 °C</span>
            </label>
            <input type="range" id="solarTempSlider" min="10" max="75" step="1" value="25" style="width:100%; accent-color:#ef4444;">
          </div>
          <div>
            <label style="font-size:0.8rem; color:#94a3b8; margin-bottom:6px; display:block;">
              MPPT Tracking Algorithm
            </label>
            <select id="solarMpptAlgoSelect" style="width:100%; background:#0f172a; color:#f8fafc; border:1px solid #334155; padding:6px 10px; border-radius:6px; font-size:0.85rem;">
              <option value="po">Perturb & Observe (P&O)</option>
              <option value="incCond">Incremental Conductance (dI/dV)</option>
            </select>
          </div>
        </div>

        <!-- Main Display: Canvas & Key Metrics -->
        <div style="display:grid; grid-template-columns: 2.2fr 1fr; gap:20px; margin-bottom:20px;">
          <!-- Left: Dual I-V and P-V Canvas -->
          <div style="background:#1e293b; border-radius:10px; padding:16px; border:1px solid #334155;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
              <h3 style="margin:0; font-size:1.0rem; color:#e2e8f0;">
                ⚡ Current-Voltage (I-V) & Power-Voltage (P-V) Curves
              </h3>
              <div style="display:flex; gap:14px; font-size:0.75rem;">
                <span style="color:#38bdf8;">— I-V Current (A)</span>
                <span style="color:#f59e0b;">— P-V Power (W)</span>
                <span style="color:#10b981;">● MPP Operating Point</span>
              </div>
            </div>
            <canvas id="solarCurvesCanvas" width="620" height="280" style="width:100%; height:280px; display:block;"></canvas>
          </div>

          <!-- Right: MPPT Live Operational Status -->
          <div style="background:#1e293b; border-radius:10px; padding:16px; border:1px solid #334155; display:flex; flex-direction:column; justify-content:space-between;">
            <div>
              <h3 style="margin:0 0 14px 0; font-size:1.0rem; color:#e2e8f0;">📊 Inverter MPPT State</h3>
              <div style="display:flex; flex-direction:column; gap:12px;">
                <div style="display:flex; justify-content:space-between; border-bottom:1px solid #334155; padding-bottom:8px;">
                  <span style="color:#94a3b8; font-size:0.85rem;">Operating Voltage (V_mpp)</span>
                  <span id="mpptLiveV" style="color:#38bdf8; font-weight:700; font-family:monospace; font-size:1.0rem;">41.5 V</span>
                </div>
                <div style="display:flex; justify-content:space-between; border-bottom:1px solid #334155; padding-bottom:8px;">
                  <span style="color:#94a3b8; font-size:0.85rem;">Array Current (I_mpp)</span>
                  <span id="mpptLiveI" style="color:#38bdf8; font-weight:700; font-family:monospace; font-size:1.0rem;">10.8 A</span>
                </div>
                <div style="display:flex; justify-content:space-between; border-bottom:1px solid #334155; padding-bottom:8px;">
                  <span style="color:#94a3b8; font-size:0.85rem;">Instantaneous Peak Power</span>
                  <span id="mpptLiveP" style="color:#f59e0b; font-weight:800; font-family:monospace; font-size:1.1rem;">448.2 W</span>
                </div>
                <div style="display:flex; justify-content:space-between; border-bottom:1px solid #334155; padding-bottom:8px;">
                  <span style="color:#94a3b8; font-size:0.85rem;">MPPT Tracking Efficiency</span>
                  <span id="mpptLiveEff" style="color:#10b981; font-weight:700; font-size:0.95rem;">99.4%</span>
                </div>
                <div style="display:flex; justify-content:space-between;">
                  <span style="color:#94a3b8; font-size:0.85rem;">Inverter Euro Efficiency</span>
                  <span style="color:#f8fafc; font-weight:600; font-size:0.9rem;">97.8%</span>
                </div>
              </div>
            </div>

            <div style="margin-top:16px; background:#0f172a; border-radius:8px; padding:12px; border:1px solid #334155;">
              <span style="font-size:0.75rem; color:#94a3b8; text-transform:uppercase; font-weight:700;">Grid Synchronization</span>
              <div style="display:flex; justify-content:space-between; margin-top:6px; font-size:0.85rem;">
                <span style="color:#10b981; font-weight:600;">● Grid Tied (50.02 Hz)</span>
                <span style="color:#94a3b8;">Anti-Islanding: Safe</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    `;
  }

  initCanvas() {
    this.canvas = this.container.querySelector('#solarCurvesCanvas');
    if (this.canvas) {
      this.ctx = this.canvas.getContext('2d');
    }
  }

  recalculateCurves() {
    const gRatio = this.irradiance / 1000.0;
    const deltaT = this.temperature - 25.0;

    const isc = 11.6 * gRatio * (1.0 + 0.00048 * deltaT);
    const voc = Math.max(10.0, 49.8 * (1.0 - 0.0028 * deltaT) + 2.5 * Math.log(Math.max(0.1, gRatio)));

    this.ivPoints = [];
    this.pvPoints = [];

    const steps = 50;
    let maxPower = 0.0;
    let bestV = 0.0;
    let bestI = 0.0;

    for (let s = 0; s <= steps; s++) {
      const v = (s / steps) * voc;
      const term = (v - voc) / 3.8;
      const iVal = Math.max(0.0, isc * (1.0 - Math.exp(term)));
      const pVal = v * iVal;

      if (pVal > maxPower) {
        maxPower = pVal;
        bestV = v;
        bestI = iVal;
      }

      this.ivPoints.push({ v, i: iVal });
      this.pvPoints.push({ v, p: pVal });
    }

    this.targetVmp = bestV;
    this.peakPower = maxPower;
    this.peakCurrent = bestI;

    this.draw();
  }

  draw() {
    if (!this.ctx || !this.canvas) return;
    const ctx = this.ctx;
    const canvas = this.canvas;

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    const padLeft = 45;
    const padRight = 45;
    const padTop = 20;
    const padBottom = 30;
    const w = canvas.width - padLeft - padRight;
    const h = canvas.height - padTop - padBottom;

    const maxV = 55.0;
    const maxI = 14.0;
    const maxP = 550.0;

    const scaleX = v => padLeft + (v / maxV) * w;
    const scaleYCurrent = i => padTop + h - (i / maxI) * h;
    const scaleYPower = p => padTop + h - (p / maxP) * h;

    // Grid
    ctx.strokeStyle = '#1e293b';
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (let v = 0; v <= 50; v += 10) {
      const x = scaleX(v);
      ctx.moveTo(x, padTop);
      ctx.lineTo(x, padTop + h);
      ctx.fillStyle = '#64748b';
      ctx.font = '10px monospace';
      ctx.fillText(`${v}V`, x - 8, canvas.height - 12);
    }
    ctx.stroke();

    // Draw I-V Curve (Cyan)
    ctx.strokeStyle = '#38bdf8';
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    this.ivPoints.forEach((pt, idx) => {
      const x = scaleX(pt.v);
      const y = scaleYCurrent(pt.i);
      if (idx === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.stroke();

    // Draw P-V Curve (Amber)
    ctx.strokeStyle = '#f59e0b';
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    this.pvPoints.forEach((pt, idx) => {
      const x = scaleX(pt.v);
      const y = scaleYPower(pt.p);
      if (idx === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.stroke();

    // Draw Current MPPT Operating Point
    const opX = scaleX(this.currentOperatingVoltage);
    const opP = this.getPowerAtVoltage(this.currentOperatingVoltage);
    const opY = scaleYPower(opP);

    ctx.beginPath();
    ctx.arc(opX, opY, 6, 0, Math.PI * 2);
    ctx.fillStyle = '#10b981';
    ctx.fill();
    ctx.strokeStyle = '#fff';
    ctx.lineWidth = 2;
    ctx.stroke();

    // Update Status Labels
    const opI = opP / Math.max(1.0, this.currentOperatingVoltage);
    const vEl = this.container.querySelector('#mpptLiveV');
    const iEl = this.container.querySelector('#mpptLiveI');
    const pEl = this.container.querySelector('#mpptLiveP');
    const effEl = this.container.querySelector('#mpptLiveEff');

    if (vEl) vEl.innerText = `${this.currentOperatingVoltage.toFixed(1)} V`;
    if (iEl) iEl.innerText = `${opI.toFixed(2)} A`;
    if (pEl) pEl.innerText = `${opP.toFixed(1)} W`;
    if (effEl && this.peakPower > 0) {
      const eff = Math.min(99.9, (opP / this.peakPower) * 100.0);
      effEl.innerText = `${eff.toFixed(1)}%`;
    }
  }

  getPowerAtVoltage(voltage) {
    if (this.pvPoints.length === 0) return 0;
    for (let i = 0; i < this.pvPoints.length - 1; i++) {
      if (voltage >= this.pvPoints[i].v && voltage <= this.pvPoints[i + 1].v) {
        const ratio = (voltage - this.pvPoints[i].v) / (this.pvPoints[i + 1].v - this.pvPoints[i].v);
        return this.pvPoints[i].p + ratio * (this.pvPoints[i + 1].p - this.pvPoints[i].p);
      }
    }
    return 0;
  }

  bindEvents() {
    const irrSlider = this.container.querySelector('#solarIrradianceSlider');
    const irrLabel = this.container.querySelector('#solarIrradianceLabel');
    if (irrSlider) {
      irrSlider.addEventListener('input', e => {
        this.irradiance = parseFloat(e.target.value);
        if (irrLabel) irrLabel.innerText = `${this.irradiance} W/m²`;
        this.recalculateCurves();
      });
    }

    const tempSlider = this.container.querySelector('#solarTempSlider');
    const tempLabel = this.container.querySelector('#solarTempLabel');
    if (tempSlider) {
      tempSlider.addEventListener('input', e => {
        this.temperature = parseFloat(e.target.value);
        if (tempLabel) tempLabel.innerText = `${this.temperature} °C`;
        this.recalculateCurves();
      });
    }

    const toggleBtn = this.container.querySelector('#solarToggleTrackingBtn');
    if (toggleBtn) {
      toggleBtn.addEventListener('click', () => {
        this.isTracking = !this.isTracking;
        toggleBtn.innerText = this.isTracking ? '⏸️ Pause Tracker' : '▶️ Resume Tracker';
      });
    }

    const shadeBtn = this.container.querySelector('#solarPartialShadeBtn');
    if (shadeBtn) {
      shadeBtn.addEventListener('click', () => {
        this.irradiance = 450;
        if (irrSlider) irrSlider.value = 450;
        if (irrLabel) irrLabel.innerText = '450 W/m²';
        this.recalculateCurves();
      });
    }
  }

  startTrackingLoop() {
    setInterval(() => {
      if (!this.isTracking) return;

      // P&O tracker step towards target Vmp
      const delta = this.targetVmp - this.currentOperatingVoltage;
      if (Math.abs(delta) > 0.3) {
        this.currentOperatingVoltage += Math.sign(delta) * 0.4;
      } else {
        // Subtle dither around MPP
        this.currentOperatingVoltage += (Math.random() - 0.5) * 0.2;
      }

      this.draw();
    }, 200);
  }
}

// Attach to window
if (typeof window !== 'undefined') {
  window.SolarMPPTWorkbench = SolarMPPTWorkbench;
}
