/**
 * FixConnect Industrial Boiler Combustion Efficiency Analyzer
 * ============================================================
 * Interactive ASME PTC 4.1 heat-loss methodology visualizer for
 * industrial boiler service technicians and burner commissioning engineers.
 */

class BoilerCombustionAnalyzer {
  constructor(containerId) {
    this.container = document.getElementById(containerId);
    if (!this.container) return;

    this.fuelType = 'natural_gas';
    this.flueTemp = 175.0; // deg C
    this.ambientTemp = 25.0;
    this.flueO2 = 3.2; // %
    this.flueCO = 18; // ppm

    this.render();
    this.initCanvas();
    this.drawLossesChart();
    this.bindEvents();
  }

  calculateLosses() {
    const deltaT = this.flueTemp - this.ambientTemp;
    const lambda = 20.9 / (20.9 - Math.max(0.2, this.flueO2));
    const excessAirPct = (lambda - 1.0) * 100.0;

    const co2Pct = 11.9 * (1.0 - (this.flueO2 / 20.9));

    // L1: Dry flue gas sensible stack loss
    const l1 = (0.38 * deltaT) / Math.max(1.0, co2Pct);

    // L3: Moisture from H2 combustion
    const l3 = 10.2; // Typical for natural gas

    // L4: Air moisture
    const l4 = 0.25;

    // L5: Unburned CO loss
    const l5 = (this.flueCO / 10000.0) * 0.45;

    // L6: Radiation casing loss
    const l6 = 1.1;

    const totalLoss = l1 + l3 + l4 + l5 + l6;
    const efficiency = Math.max(50.0, Math.min(96.0, 100.0 - totalLoss));

    return {
      lambda,
      excessAirPct,
      co2Pct,
      l1,
      l3,
      l4,
      l5,
      l6,
      totalLoss,
      efficiency
    };
  }

  render() {
    const calc = this.calculateLosses();

    this.container.innerHTML = `
      <div class="boiler-analyzer-wrapper" style="background:#0f172a; color:#f8fafc; border-radius:12px; padding:20px; font-family:system-ui,-apple-system,sans-serif;">
        <!-- Header -->
        <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid #1e293b; padding-bottom:14px; margin-bottom:16px;">
          <div>
            <h2 style="margin:0; font-size:1.3rem; color:#f97316; display:flex; align-items:center; gap:8px;">
              <span>🔥</span> Industrial Boiler Combustion & Flue Gas Analyzer
            </h2>
            <p style="margin:4px 0 0 0; color:#94a3b8; font-size:0.85rem;">
              ASME PTC 4.1 Heat-Loss Balancing, O₂ Trim & Stack Efficiency Optimization
            </p>
          </div>
          <div style="background:#1e293b; padding:6px 14px; border-radius:6px; border:1px solid #334155; text-align:right;">
            <span style="font-size:0.75rem; color:#94a3b8; display:block;">Net Boiler Efficiency</span>
            <span id="boilerEffHeader" style="font-size:1.3rem; font-weight:800; color:#10b981;">
              ${calc.efficiency.toFixed(1)}%
            </span>
          </div>
        </div>

        <!-- Sliders Grid -->
        <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap:14px; background:#1e293b; padding:14px; border-radius:8px; margin-bottom:20px;">
          <div>
            <label style="display:flex; justify-content:space-between; font-size:0.8rem; color:#94a3b8; margin-bottom:6px;">
              <span>Flue Gas Temp</span>
              <span id="boilerFlueTempLabel" style="color:#f97316; font-weight:700;">175 °C</span>
            </label>
            <input type="range" id="boilerFlueTempSlider" min="110" max="300" step="5" value="175" style="width:100%; accent-color:#f97316;">
          </div>
          <div>
            <label style="display:flex; justify-content:space-between; font-size:0.8rem; color:#94a3b8; margin-bottom:6px;">
              <span>Flue Oxygen (O₂)</span>
              <span id="boilerO2Label" style="color:#38bdf8; font-weight:700;">3.2%</span>
            </label>
            <input type="range" id="boilerO2Slider" min="1.0" max="10.0" step="0.2" value="3.2" style="width:100%; accent-color:#38bdf8;">
          </div>
          <div>
            <label style="display:flex; justify-content:space-between; font-size:0.8rem; color:#94a3b8; margin-bottom:6px;">
              <span>CO Emissions</span>
              <span id="boilerCOLabel" style="color:#fbbf24; font-weight:700;">18 ppm</span>
            </label>
            <input type="range" id="boilerCOSlider" min="0" max="250" step="5" value="18" style="width:100%; accent-color:#fbbf24;">
          </div>
        </div>

        <!-- Chart & Stack Breakdown -->
        <div style="display:grid; grid-template-columns: 2fr 1fr; gap:20px;">
          <!-- Heat Loss Canvas -->
          <div style="background:#1e293b; border-radius:10px; padding:16px; border:1px solid #334155;">
            <h3 style="margin:0 0 10px 0; font-size:1.0rem; color:#e2e8f0;">
              📊 ASME PTC 4.1 Heat-Loss Component Distribution (%)
            </h3>
            <canvas id="boilerLossCanvas" width="600" height="240" style="width:100%; height:240px; display:block;"></canvas>
          </div>

          <!-- Stoichiometric Summary -->
          <div style="background:#1e293b; border-radius:10px; padding:16px; border:1px solid #334155; display:flex; flex-direction:column; justify-content:space-between;">
            <div>
              <h3 style="margin:0 0 12px 0; font-size:1.0rem; color:#e2e8f0;">⚡ Stoichiometric Trim</h3>
              <div style="display:flex; flex-direction:column; gap:8px; font-size:0.85rem;">
                <div style="display:flex; justify-content:space-between; border-bottom:1px solid #334155; padding-bottom:6px;">
                  <span style="color:#94a3b8;">Excess Air Ratio (λ)</span>
                  <span id="boilerLambdaVal" style="color:#38bdf8; font-weight:700;">${calc.lambda.toFixed(2)}</span>
                </div>
                <div style="display:flex; justify-content:space-between; border-bottom:1px solid #334155; padding-bottom:6px;">
                  <span style="color:#94a3b8;">Excess Air Volume</span>
                  <span id="boilerExcessAirVal" style="color:#f8fafc; font-weight:700;">+${calc.excessAirPct.toFixed(1)}%</span>
                </div>
                <div style="display:flex; justify-content:space-between; border-bottom:1px solid #334155; padding-bottom:6px;">
                  <span style="color:#94a3b8;">Calculated CO₂</span>
                  <span id="boilerCO2Val" style="color:#f8fafc; font-weight:700;">${calc.co2Pct.toFixed(1)}%</span>
                </div>
                <div style="display:flex; justify-content:space-between;">
                  <span style="color:#94a3b8;">Total Stack Heat Loss</span>
                  <span id="boilerLossVal" style="color:#ef4444; font-weight:700;">${calc.totalLoss.toFixed(1)}%</span>
                </div>
              </div>
            </div>

            <div style="margin-top:12px; background:#0f172a; border-radius:8px; padding:10px; border:1px solid #334155; font-size:0.8rem; color:#34d399;">
              <span>✅</span> Optimum O₂ setpoint: 3.0% - 3.5% (Max fuel economy, minimal NOx).
            </div>
          </div>
        </div>
      </div>
    `;
  }

  initCanvas() {
    this.canvas = this.container.querySelector('#boilerLossCanvas');
    if (this.canvas) {
      this.ctx = this.canvas.getContext('2d');
    }
  }

  drawLossesChart() {
    if (!this.ctx || !this.canvas) return;
    const ctx = this.ctx;
    const canvas = this.canvas;
    const calc = this.calculateLosses();

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    const categories = [
      { name: 'L1: Dry Flue Gas', val: calc.l1, color: '#f97316' },
      { name: 'L3: H2 Moisture', val: calc.l3, color: '#38bdf8' },
      { name: 'L4: Air Moisture', val: calc.l4, color: '#818cf8' },
      { name: 'L5: CO Unburned', val: calc.l5, color: '#fbbf24' },
      { name: 'L6: Casing Loss', val: calc.l6, color: '#ec4899' }
    ];

    const padLeft = 140;
    const padRight = 50;
    const barHeight = 24;
    const spacing = 18;
    const startY = 25;
    const maxVal = 15.0; // % scale

    categories.forEach((cat, idx) => {
      const y = startY + idx * (barHeight + spacing);

      // Label
      ctx.fillStyle = '#cbd5e1';
      ctx.font = '11px sans-serif';
      ctx.textAlign = 'right';
      ctx.fillText(cat.name, padLeft - 12, y + barHeight / 2 + 4);

      // Bar
      const w = ((cat.val / maxVal) * (canvas.width - padLeft - padRight));
      ctx.fillStyle = cat.color;
      ctx.fillRect(padLeft, y, Math.max(4, w), barHeight);

      // Value label
      ctx.fillStyle = '#f8fafc';
      ctx.font = 'bold 11px monospace';
      ctx.textAlign = 'left';
      ctx.fillText(`${cat.val.toFixed(2)}%`, padLeft + w + 8, y + barHeight / 2 + 4);
    });
  }

  bindEvents() {
    const tempSlider = this.container.querySelector('#boilerFlueTempSlider');
    const tempLabel = this.container.querySelector('#boilerFlueTempLabel');
    if (tempSlider) {
      tempSlider.addEventListener('input', e => {
        this.flueTemp = parseFloat(e.target.value);
        if (tempLabel) tempLabel.innerText = `${this.flueTemp} °C`;
        this.updateView();
      });
    }

    const o2Slider = this.container.querySelector('#boilerO2Slider');
    const o2Label = this.container.querySelector('#boilerO2Label');
    if (o2Slider) {
      o2Slider.addEventListener('input', e => {
        this.flueO2 = parseFloat(e.target.value);
        if (o2Label) o2Label.innerText = `${this.flueO2.toFixed(1)}%`;
        this.updateView();
      });
    }

    const coSlider = this.container.querySelector('#boilerCOSlider');
    const coLabel = this.container.querySelector('#boilerCOLabel');
    if (coSlider) {
      coSlider.addEventListener('input', e => {
        this.flueCO = parseFloat(e.target.value);
        if (coLabel) coLabel.innerText = `${this.flueCO} ppm`;
        this.updateView();
      });
    }
  }

  updateView() {
    const calc = this.calculateLosses();
    const effEl = this.container.querySelector('#boilerEffHeader');
    const lambdaEl = this.container.querySelector('#boilerLambdaVal');
    const excessEl = this.container.querySelector('#boilerExcessAirVal');
    const co2El = this.container.querySelector('#boilerCO2Val');
    const lossEl = this.container.querySelector('#boilerLossVal');

    if (effEl) effEl.innerText = `${calc.efficiency.toFixed(1)}%`;
    if (lambdaEl) lambdaEl.innerText = calc.lambda.toFixed(2);
    if (excessEl) excessEl.innerText = `+${calc.excessAirPct.toFixed(1)}%`;
    if (co2El) co2El.innerText = `${calc.co2Pct.toFixed(1)}%`;
    if (lossEl) lossEl.innerText = `${calc.totalLoss.toFixed(1)}%`;

    this.drawLossesChart();
  }
}

// Attach to window
if (typeof window !== 'undefined') {
  window.BoilerCombustionAnalyzer = BoilerCombustionAnalyzer;
}
