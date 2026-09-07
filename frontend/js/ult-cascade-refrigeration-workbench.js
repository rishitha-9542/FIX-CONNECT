/**
 * FixConnect Ultra-Low Temperature (-86°C) Cascade Refrigeration Workbench
 * =========================================================================
 * Interactive field diagnostics tool for biomedical cold storage technicians.
 * Visualizes interstage cascade condenser heat exchanger pinch point, dual-circuit
 * pressure-enthalpy state points, and power outage thermal holdover curves.
 */

class ULTCascadeRefrigerationWorkbench {
  constructor(containerId) {
    this.container = document.getElementById(containerId);
    if (!this.container) return;

    this.cabinetTemp = -81.2;
    this.highDischargeP = 18.2; // bar
    this.highSuctionP = 1.6;    // bar
    this.lowDischargeP = 14.1;  // bar
    this.lowSuctionP = 0.85;    // bar
    this.cascadeHexDeltaT = 4.1; // deg C pinch point

    this.render();
    this.initCanvas();
    this.drawThermodynamicCycle();
    this.bindEvents();
    this.startLiveLoop();
  }

  render() {
    this.container.innerHTML = `
      <div class="ult-workbench-wrapper" style="background:#0f172a; color:#f8fafc; border-radius:12px; padding:20px; font-family:system-ui,-apple-system,sans-serif;">
        <!-- Header -->
        <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid #1e293b; padding-bottom:14px; margin-bottom:16px;">
          <div>
            <h2 style="margin:0; font-size:1.3rem; color:#38bdf8; display:flex; align-items:center; gap:8px;">
              <span>🧊</span> ULT Cascade -86°C Dual-Circuit Refrigeration
            </h2>
            <p style="margin:4px 0 0 0; color:#94a3b8; font-size:0.85rem;">
              High Stage (R449A) & Low Stage (R170 Ethane) Interstage Thermal Coupling
            </p>
          </div>
          <div style="background:#1e293b; padding:6px 14px; border-radius:6px; border:1px solid #334155; text-align:right;">
            <span style="font-size:0.75rem; color:#94a3b8; display:block;">Cabinet Core Temperature</span>
            <span id="ultCabinetTempText" style="font-size:1.4rem; font-weight:800; color:#38bdf8; font-family:monospace;">
              ${this.cabinetTemp.toFixed(1)} °C
            </span>
          </div>
        </div>

        <!-- Pressures & Status Cards Grid -->
        <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap:14px; margin-bottom:20px;">
          <!-- High Stage -->
          <div style="background:#1e293b; border-radius:10px; padding:14px; border:1px solid #334155;">
            <div style="display:flex; justify-content:space-between; margin-bottom:6px;">
              <span style="color:#f59e0b; font-weight:700; font-size:0.8rem;">HIGH STAGE (R449A)</span>
              <span style="color:#10b981; font-size:0.75rem;">RUNNING</span>
            </div>
            <div style="display:flex; justify-content:space-between; font-size:0.85rem; padding:4px 0;">
              <span style="color:#94a3b8;">Discharge:</span>
              <span id="ultHighDVal" style="color:#f8fafc; font-weight:700;">${this.highDischargeP} bar</span>
            </div>
            <div style="display:flex; justify-content:space-between; font-size:0.85rem; padding:4px 0;">
              <span style="color:#94a3b8;">Suction:</span>
              <span id="ultHighSVal" style="color:#f8fafc; font-weight:700;">${this.highSuctionP} bar</span>
            </div>
          </div>

          <!-- Low Stage -->
          <div style="background:#1e293b; border-radius:10px; padding:14px; border:1px solid #334155;">
            <div style="display:flex; justify-content:space-between; margin-bottom:6px;">
              <span style="color:#38bdf8; font-weight:700; font-size:0.8rem;">LOW STAGE (R170)</span>
              <span style="color:#10b981; font-size:0.75rem;">RUNNING</span>
            </div>
            <div style="display:flex; justify-content:space-between; font-size:0.85rem; padding:4px 0;">
              <span style="color:#94a3b8;">Discharge:</span>
              <span id="ultLowDVal" style="color:#f8fafc; font-weight:700;">${this.lowDischargeP} bar</span>
            </div>
            <div style="display:flex; justify-content:space-between; font-size:0.85rem; padding:4px 0;">
              <span style="color:#94a3b8;">Suction:</span>
              <span id="ultLowSVal" style="color:#f8fafc; font-weight:700;">${this.lowSuctionP} bar</span>
            </div>
          </div>

          <!-- Cascade Interstage HEX -->
          <div style="background:#1e293b; border-radius:10px; padding:14px; border:1px solid #334155;">
            <span style="color:#94a3b8; font-size:0.75rem; font-weight:700;">INTERSTAGE HEX COUPLING</span>
            <div style="margin:8px 0;">
              <span id="ultHexPinchVal" style="font-size:1.6rem; font-weight:800; color:#10b981; font-family:monospace;">
                ${this.cascadeHexDeltaT.toFixed(1)} K
              </span>
              <span style="color:#94a3b8; font-size:0.85rem;"> Pinch ΔT</span>
            </div>
            <span style="font-size:0.75rem; color:#94a3b8;">Normal Range: 3.0K - 6.0K</span>
          </div>

          <!-- Holdover Time -->
          <div style="background:#1e293b; border-radius:10px; padding:14px; border:1px solid #334155;">
            <span style="color:#94a3b8; font-size:0.75rem; font-weight:700;">OUTAGE HOLDOVER (-50°C)</span>
            <div style="margin:8px 0;">
              <span style="font-size:1.6rem; font-weight:800; color:#f8fafc; font-family:monospace;">
                8.4
              </span>
              <span style="color:#94a3b8; font-size:0.85rem;"> Hours</span>
            </div>
            <span style="font-size:0.75rem; color:#34d399;">VIP Aerogel Panels Installed</span>
          </div>
        </div>

        <!-- Canvas Schematics -->
        <div style="background:#1e293b; border-radius:10px; padding:16px; border:1px solid #334155;">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
            <h3 style="margin:0; font-size:1.0rem; color:#e2e8f0;">🔄 Dual-Loop Cascade Thermodynamic Architecture</h3>
            <div style="display:flex; gap:12px; font-size:0.75rem;">
              <span style="color:#f59e0b;">■ High-Stage Loop (Condenses at Ambient)</span>
              <span style="color:#38bdf8;">■ Low-Stage Loop (Cools Deep Freeze Cabinet)</span>
            </div>
          </div>
          <canvas id="ultCascadeCanvas" width="620" height="220" style="width:100%; height:220px; display:block;"></canvas>
        </div>
      </div>
    `;
  }

  initCanvas() {
    this.canvas = this.container.querySelector('#ultCascadeCanvas');
    if (this.canvas) {
      this.ctx = this.canvas.getContext('2d');
    }
  }

  drawThermodynamicCycle() {
    if (!this.ctx || !this.canvas) return;
    const ctx = this.ctx;
    const canvas = this.canvas;
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // High stage loop (left)
    ctx.strokeStyle = '#f59e0b';
    ctx.lineWidth = 2.5;
    ctx.strokeRect(40, 30, 220, 160);

    ctx.fillStyle = '#f59e0b';
    ctx.font = 'bold 12px sans-serif';
    ctx.fillText('High Stage Circuit (R449A)', 50, 50);
    ctx.fillStyle = '#94a3b8';
    ctx.font = '11px monospace';
    ctx.fillText('Condenser (+40°C)', 50, 80);
    ctx.fillText('Compressor 1 (Scroll)', 50, 110);
    ctx.fillText('Evap: Cascade HEX (-30°C)', 50, 165);

    // Cascade Condenser (Center Overlap)
    ctx.fillStyle = '#1e293b';
    ctx.fillRect(230, 130, 160, 55);
    ctx.strokeStyle = '#10b981';
    ctx.lineWidth = 2;
    ctx.strokeRect(230, 130, 160, 55);
    ctx.fillStyle = '#34d399';
    ctx.font = 'bold 11px sans-serif';
    ctx.fillText('Cascade Plate HEX', 255, 152);
    ctx.font = '10px monospace';
    ctx.fillText('Pinch ΔT = 4.1K', 270, 170);

    // Low stage loop (right)
    ctx.strokeStyle = '#38bdf8';
    ctx.lineWidth = 2.5;
    ctx.strokeRect(360, 30, 220, 160);

    ctx.fillStyle = '#38bdf8';
    ctx.font = 'bold 12px sans-serif';
    ctx.fillText('Low Stage Circuit (R170)', 370, 50);
    ctx.fillStyle = '#94a3b8';
    ctx.font = '11px monospace';
    ctx.fillText('Cascade Condenser (-25°C)', 370, 80);
    ctx.fillText('Compressor 2 (Special Cryo)', 370, 110);
    ctx.fillText('Cabinet Evaporator (-86°C)', 370, 165);
  }

  bindEvents() {}

  startLiveLoop() {
    setInterval(() => {
      const delta = (Math.random() - 0.5) * 0.1;
      this.cabinetTemp = parseFloat((this.cabinetTemp + delta).toFixed(2));
      const el = this.container.querySelector('#ultCabinetTempText');
      if (el) el.innerText = `${this.cabinetTemp.toFixed(1)} °C`;
    }, 3000);
  }
}

// Attach to window
if (typeof window !== 'undefined') {
  window.ULTCascadeRefrigerationWorkbench = ULTCascadeRefrigerationWorkbench;
}
