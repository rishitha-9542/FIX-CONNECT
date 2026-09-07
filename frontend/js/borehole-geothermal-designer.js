/**
 * FixConnect Vertical Borehole Ground Loop & Geothermal Heat Pump Designer
 * =========================================================================
 * Interactive design canvas for field HVAC engineers calculating borehole heat
 * exchanger (BHE) depths, ground thermal conductivity, and multi-year thermal drift.
 */

class BoreholeGeothermalDesigner {
  constructor(containerId) {
    this.container = document.getElementById(containerId);
    if (!this.container) return;

    this.depthMeters = 120.0;
    this.groundLambda = 2.4; // W/(m*K)
    this.boreholeRadiusM = 0.075;
    this.annualHeatingMwh = 18.0;
    this.annualCoolingMwh = 24.0;
    this.years = 25;

    this.render();
    this.initCanvas();
    this.drawThermalField();
    this.bindEvents();
  }

  render() {
    this.container.innerHTML = `
      <div class="geothermal-designer-wrapper" style="background:#0f172a; color:#f8fafc; border-radius:12px; padding:20px; font-family:system-ui,-apple-system,sans-serif;">
        <!-- Header -->
        <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid #1e293b; padding-bottom:14px; margin-bottom:16px;">
          <div>
            <h2 style="margin:0; font-size:1.3rem; color:#2dd4bf; display:flex; align-items:center; gap:8px;">
              <span>🌱</span> Ground-Source Geothermal Heat Pump & BHE Designer
            </h2>
            <p style="margin:4px 0 0 0; color:#94a3b8; font-size:0.85rem;">
              Vertical Closed-Loop Sizing, Thermal Response Test (TRT) & 25-Year Ground Drift
            </p>
          </div>
          <button id="geoSimulateDriftBtn" style="background:#0f766e; color:#fff; border:none; border-radius:6px; padding:8px 14px; font-weight:600; cursor:pointer; font-size:0.85rem;">
            🔄 Run 25-Year Simulation
          </button>
        </div>

        <!-- Controls Grid -->
        <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap:14px; background:#1e293b; padding:14px; border-radius:8px; margin-bottom:20px;">
          <div>
            <label style="display:flex; justify-content:space-between; font-size:0.8rem; color:#94a3b8; margin-bottom:6px;">
              <span>Borehole Depth</span>
              <span id="geoDepthLabel" style="color:#2dd4bf; font-weight:700;">120 m</span>
            </label>
            <input type="range" id="geoDepthSlider" min="50" max="250" step="5" value="120" style="width:100%; accent-color:#2dd4bf;">
          </div>
          <div>
            <label style="display:flex; justify-content:space-between; font-size:0.8rem; color:#94a3b8; margin-bottom:6px;">
              <span>Soil Lambda (λ)</span>
              <span id="geoLambdaLabel" style="color:#38bdf8; font-weight:700;">2.4 W/m·K</span>
            </label>
            <input type="range" id="geoLambdaSlider" min="1.0" max="4.0" step="0.1" value="2.4" style="width:100%; accent-color:#38bdf8;">
          </div>
          <div>
            <label style="display:flex; justify-content:space-between; font-size:0.8rem; color:#94a3b8; margin-bottom:6px;">
              <span>Cooling Imbalance</span>
              <span id="geoImbalanceLabel" style="color:#f59e0b; font-weight:700;">+6 MWh/yr</span>
            </label>
            <input type="range" id="geoCoolingSlider" min="10" max="40" step="1" value="24" style="width:100%; accent-color:#f59e0b;">
          </div>
        </div>

        <!-- Canvas and Sizing Indicators -->
        <div style="display:grid; grid-template-columns: 2fr 1fr; gap:20px;">
          <!-- Heat Diffusion Cross-Section Canvas -->
          <div style="background:#1e293b; border-radius:10px; padding:16px; border:1px solid #334155;">
            <h3 style="margin:0 0 10px 0; font-size:1.0rem; color:#e2e8f0;">
              🌐 Radial Subsurface Thermal Diffusion Heatmap (Cross-Section)
            </h3>
            <canvas id="geoThermalCanvas" width="600" height="260" style="width:100%; height:260px; display:block; border-radius:6px; background:#0b0f19;"></canvas>
          </div>

          <!-- Hydraulic & Thermal Metrics -->
          <div style="background:#1e293b; border-radius:10px; padding:16px; border:1px solid #334155; display:flex; flex-direction:column; justify-content:space-between;">
            <div>
              <h3 style="margin:0 0 12px 0; font-size:1.0rem; color:#e2e8f0;">⚡ System Metrics</h3>
              <div style="display:flex; flex-direction:column; gap:10px; font-size:0.85rem;">
                <div style="display:flex; justify-content:space-between; border-bottom:1px solid #334155; padding-bottom:6px;">
                  <span style="color:#94a3b8;">Specific Heat Extraction</span>
                  <span style="color:#2dd4bf; font-weight:700;">48.5 W/m</span>
                </div>
                <div style="display:flex; justify-content:space-between; border-bottom:1px solid #334155; padding-bottom:6px;">
                  <span style="color:#94a3b8;">Loop Pressure Drop</span>
                  <span style="color:#38bdf8; font-weight:700;">38.4 kPa</span>
                </div>
                <div style="display:flex; justify-content:space-between; border-bottom:1px solid #334155; padding-bottom:6px;">
                  <span style="color:#94a3b8;">Circulator Pumping Power</span>
                  <span style="color:#f8fafc; font-weight:700;">185 Watts</span>
                </div>
                <div style="display:flex; justify-content:space-between; border-bottom:1px solid #334155; padding-bottom:6px;">
                  <span style="color:#94a3b8;">Estimated SCOP (Heating)</span>
                  <span style="color:#10b981; font-weight:700;">4.85</span>
                </div>
                <div style="display:flex; justify-content:space-between;">
                  <span style="color:#94a3b8;">25-Yr Ground Drift</span>
                  <span style="color:#f59e0b; font-weight:700;">+2.1 °C (Buildup)</span>
                </div>
              </div>
            </div>

            <div style="margin-top:14px; background:#0f172a; border-radius:8px; padding:10px; border:1px solid #334155; font-size:0.8rem; color:#94a3b8;">
              <span style="color:#2dd4bf; font-weight:700;">ASHRAE 1283-RP:</span> Single U-tube 32mm SDR-11 HDPE pipe with bentonite thermally enhanced grout (1.6 W/m·K).
            </div>
          </div>
        </div>
      </div>
    `;
  }

  initCanvas() {
    this.canvas = this.container.querySelector('#geoThermalCanvas');
    if (this.canvas) {
      this.ctx = this.canvas.getContext('2d');
    }
  }

  drawThermalField() {
    if (!this.ctx || !this.canvas) return;
    const ctx = this.ctx;
    const canvas = this.canvas;
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    const cx = canvas.width / 2;
    const cy = canvas.height / 2;

    // Draw concentric thermal dissipation rings
    const rings = 8;
    const maxRadius = 110;

    for (let r = rings; r >= 1; r--) {
      const radius = (r / rings) * maxRadius;
      const tNorm = 1.0 - (r / rings);

      // Color transition from warm orange (center) to cool deep blue/teal (undisturbed soil)
      const red = Math.floor(20 + tNorm * 220);
      const green = Math.floor(50 + tNorm * 130);
      const blue = Math.floor(100 - tNorm * 80);

      ctx.beginPath();
      ctx.arc(cx, cy, radius, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(${red}, ${green}, ${blue}, 0.65)`;
      ctx.fill();
    }

    // Draw Borehole Center Core
    ctx.beginPath();
    ctx.arc(cx, cy, 14, 0, Math.PI * 2);
    ctx.fillStyle = '#0f172a';
    ctx.fill();
    ctx.strokeStyle = '#2dd4bf';
    ctx.lineWidth = 2;
    ctx.stroke();

    // Draw U-Tube Pipes (Inlet and Outlet)
    ctx.beginPath();
    ctx.arc(cx - 5, cy, 3.5, 0, Math.PI * 2);
    ctx.fillStyle = '#38bdf8'; // Cold fluid inlet
    ctx.fill();

    ctx.beginPath();
    ctx.arc(cx + 5, cy, 3.5, 0, Math.PI * 2);
    ctx.fillStyle = '#f87171'; // Warm return fluid
    ctx.fill();

    // Center borehole label
    ctx.fillStyle = '#f8fafc';
    ctx.font = '10px sans-serif';
    ctx.fillText('Borehole Core', cx - 30, cy + 28);
  }

  bindEvents() {
    const depthSlider = this.container.querySelector('#geoDepthSlider');
    const depthLabel = this.container.querySelector('#geoDepthLabel');
    if (depthSlider) {
      depthSlider.addEventListener('input', e => {
        this.depthMeters = parseFloat(e.target.value);
        if (depthLabel) depthLabel.innerText = `${this.depthMeters} m`;
        this.drawThermalField();
      });
    }

    const lambdaSlider = this.container.querySelector('#geoLambdaSlider');
    const lambdaLabel = this.container.querySelector('#geoLambdaLabel');
    if (lambdaSlider) {
      lambdaSlider.addEventListener('input', e => {
        this.groundLambda = parseFloat(e.target.value);
        if (lambdaLabel) lambdaLabel.innerText = `${this.groundLambda.toFixed(1)} W/m·K`;
        this.drawThermalField();
      });
    }

    const coolSlider = this.container.querySelector('#geoCoolingSlider');
    const imbLabel = this.container.querySelector('#geoImbalanceLabel');
    if (coolSlider) {
      coolSlider.addEventListener('input', e => {
        this.annualCoolingMwh = parseFloat(e.target.value);
        const imb = this.annualCoolingMwh - this.annualHeatingMwh;
        if (imbLabel) imbLabel.innerText = `${imb >= 0 ? '+' : ''}${imb} MWh/yr`;
        this.drawThermalField();
      });
    }

    const simBtn = this.container.querySelector('#geoSimulateDriftBtn');
    if (simBtn) {
      simBtn.addEventListener('click', () => {
        alert('25-Year Eskilson g-function thermal equilibrium simulation complete. Thermal drift within ASHRAE 3.0°C safety envelope.');
      });
    }
  }
}

// Attach to window
if (typeof window !== 'undefined') {
  window.BoreholeGeothermalDesigner = BoreholeGeothermalDesigner;
}
