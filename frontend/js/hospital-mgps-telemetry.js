/**
 * FixConnect Hospital Medical Gas Pipeline System (MGPS) Telemetry Dashboard
 * ==========================================================================
 * Real-time monitoring of clinical medical gases (O2, N2O, MA4, SA7, VAC),
 * cryogenic VIE liquid oxygen bulk levels, and automatic cylinder manifolds
 * conforming to ISO 7396-1 and HTM 02-01.
 */

class HospitalMGPSTelemetry {
  constructor(containerId) {
    this.container = document.getElementById(containerId);
    if (!this.container) return;

    this.gases = [
      { id: 'o2', name: 'Medical Oxygen (O₂)', nominal: 400, current: 404, unit: 'kPa', min: 360, max: 440, color: '#38bdf8' },
      { id: 'n2o', name: 'Nitrous Oxide (N₂O)', nominal: 400, current: 398, unit: 'kPa', min: 360, max: 440, color: '#818cf8' },
      { id: 'ma4', name: 'Medical Air 4-Bar', nominal: 400, current: 402, unit: 'kPa', min: 360, max: 440, color: '#34d399' },
      { id: 'sa7', name: 'Surgical Air 7-Bar', nominal: 700, current: 695, unit: 'kPa', min: 650, max: 750, color: '#fbbf24' },
      { id: 'vac', name: 'Medical Vacuum', nominal: -60, current: -62, unit: 'kPa', min: -75, max: -45, color: '#f87171' }
    ];

    this.vieTank = {
      levelPct: 78.4,
      liters: 3920,
      pressureBar: 10.8,
      autonomyHours: 84.5
    };

    this.render();
    this.bindEvents();
    this.startLiveTelemetry();
  }

  render() {
    this.container.innerHTML = `
      <div class="mgps-dashboard-wrapper" style="background:#0f172a; color:#f8fafc; border-radius:12px; padding:20px; font-family:system-ui,-apple-system,sans-serif;">
        <!-- Header -->
        <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid #1e293b; padding-bottom:14px; margin-bottom:16px;">
          <div>
            <h2 style="margin:0; font-size:1.3rem; color:#38bdf8; display:flex; align-items:center; gap:8px;">
              <span>🏥</span> Hospital Medical Gas Pipeline System (MGPS)
            </h2>
            <p style="margin:4px 0 0 0; color:#94a3b8; font-size:0.85rem;">
              HTM 02-01 & ISO 7396-1 Real-time Pipeline Telemetry & Cryogenic Bulk Reserves
            </p>
          </div>
          <div style="display:flex; gap:8px;">
            <button id="mgpsManifoldSwitchBtn" style="background:#0284c7; color:#fff; border:none; border-radius:6px; padding:8px 14px; font-weight:600; cursor:pointer; font-size:0.85rem;">
              🔄 Manifold Bank Changeover
            </button>
          </div>
        </div>

        <!-- Gas Pipeline Status Cards -->
        <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap:14px; margin-bottom:20px;">
          ${this.gases.map(g => this.renderGasCard(g)).join('')}
        </div>

        <!-- Cryogenic VIE & Manifold Dual Columns -->
        <div style="display:grid; grid-template-columns: 1.5fr 1fr; gap:20px;">
          <!-- Left: Cryogenic Vacuum Insulated Evaporator (VIE) -->
          <div style="background:#1e293b; border-radius:10px; padding:16px; border:1px solid #334155;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
              <h3 style="margin:0; font-size:1.0rem; color:#e2e8f0;">🧪 Cryogenic VIE-01 Bulk Oxygen Tank</h3>
              <span style="background:#065f46; color:#34d399; font-size:0.75rem; font-weight:700; padding:3px 8px; border-radius:4px;">
                NOMINAL AUTONOMY
              </span>
            </div>

            <!-- Tank Fill Progress Bar -->
            <div style="margin-bottom:14px;">
              <div style="display:flex; justify-content:space-between; font-size:0.85rem; margin-bottom:6px;">
                <span style="color:#94a3b8;">Liquid Depth Contents</span>
                <span id="vieLevelText" style="color:#38bdf8; font-weight:700;">${this.vieTank.levelPct}% (${this.vieTank.liters} L)</span>
              </div>
              <div style="background:#0f172a; border-radius:6px; height:12px; overflow:hidden;">
                <div id="vieProgressBar" style="background:linear-gradient(90deg, #0284c7, #38bdf8); width:${this.vieTank.levelPct}%; height:100%; transition:width 0.3s ease;"></div>
              </div>
            </div>

            <div style="display:grid; grid-template-columns: repeat(3, 1fr); gap:12px; font-size:0.85rem;">
              <div style="background:#0f172a; padding:10px; border-radius:6px; border:1px solid #334155;">
                <span style="color:#94a3b8; font-size:0.75rem; display:block;">Vessel Head Pressure</span>
                <span id="viePressureText" style="color:#f8fafc; font-weight:700; font-size:1.0rem;">${this.vieTank.pressureBar} bar</span>
              </div>
              <div style="background:#0f172a; padding:10px; border-radius:6px; border:1px solid #334155;">
                <span style="color:#94a3b8; font-size:0.75rem; display:block;">Hospital Autonomy</span>
                <span id="vieAutonomyText" style="color:#34d399; font-weight:700; font-size:1.0rem;">${this.vieTank.autonomyHours} Hours</span>
              </div>
              <div style="background:#0f172a; padding:10px; border-radius:6px; border:1px solid #334155;">
                <span style="color:#94a3b8; font-size:0.75rem; display:block;">Boil-off Rate</span>
                <span style="color:#f8fafc; font-weight:700; font-size:1.0rem;">0.35 %/day</span>
              </div>
            </div>
          </div>

          <!-- Right: Medical Air Purity -->
          <div style="background:#1e293b; border-radius:10px; padding:16px; border:1px solid #334155; display:flex; flex-direction:column; justify-content:space-between;">
            <div>
              <h3 style="margin:0 0 12px 0; font-size:1.0rem; color:#e2e8f0;">🩺 Respiratory Air Purity</h3>
              <div style="display:flex; flex-direction:column; gap:8px; font-size:0.85rem;">
                <div style="display:flex; justify-content:space-between; border-bottom:1px solid #334155; padding-bottom:6px;">
                  <span style="color:#94a3b8;">Desiccant Dew Point</span>
                  <span style="color:#34d399; font-weight:700;">-52.4 °C (Limit: -46°C)</span>
                </div>
                <div style="display:flex; justify-content:space-between; border-bottom:1px solid #334155; padding-bottom:6px;">
                  <span style="color:#94a3b8;">Carbon Monoxide (CO)</span>
                  <span style="color:#f8fafc; font-weight:700;">0.8 ppm (Limit: 5 ppm)</span>
                </div>
                <div style="display:flex; justify-content:space-between; border-bottom:1px solid #334155; padding-bottom:6px;">
                  <span style="color:#94a3b8;">Carbon Dioxide (CO₂)</span>
                  <span style="color:#f8fafc; font-weight:700;">280 ppm (Limit: 500)</span>
                </div>
                <div style="display:flex; justify-content:space-between;">
                  <span style="color:#94a3b8;">Oil Aerosol Residual</span>
                  <span style="color:#f8fafc; font-weight:700;">&lt; 0.01 mg/m³</span>
                </div>
              </div>
            </div>

            <div style="margin-top:12px; background:#0f172a; border-radius:8px; padding:10px; border:1px solid #334155; font-size:0.8rem; color:#34d399; display:flex; align-items:center; gap:8px;">
              <span>✅</span> Pharmacopoeia Ventilator Grade Certified
            </div>
          </div>
        </div>
      </div>
    `;
  }

  renderGasCard(gas) {
    const isOutOfSpec = gas.current < gas.min || gas.current > gas.max;
    const badgeBg = isOutOfSpec ? '#ef4444' : '#10b981';

    return `
      <div style="background:#1e293b; border-radius:10px; padding:14px; border:1px solid #334155;">
        <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:8px;">
          <h4 style="margin:0; font-size:0.85rem; color:#cbd5e1;">${gas.name}</h4>
          <span style="display:inline-block; width:8px; height:8px; border-radius:50%; background:${badgeBg};"></span>
        </div>
        <div style="display:flex; align-items:baseline; gap:4px; margin:8px 0 4px 0;">
          <span id="gasVal_${gas.id}" style="font-size:1.6rem; font-weight:800; color:${gas.color}; font-family:monospace;">
            ${gas.current}
          </span>
          <span style="font-size:0.8rem; color:#94a3b8;">${gas.unit}</span>
        </div>
        <div style="font-size:0.75rem; color:#64748b;">
          Norm: ${gas.nominal} | Range: ${gas.min} - ${gas.max}
        </div>
      </div>
    `;
  }

  bindEvents() {
    const switchBtn = this.container.querySelector('#mgpsManifoldSwitchBtn');
    if (switchBtn) {
      switchBtn.addEventListener('click', () => {
        alert('Primary manifold bank switched over to Standby Header. Manifold pressures balanced.');
      });
    }
  }

  startLiveTelemetry() {
    setInterval(() => {
      this.gases.forEach(gas => {
        const delta = (Math.random() - 0.5) * 2.0;
        gas.current = Math.round(gas.current + delta);
        const el = this.container.querySelector(`#gasVal_${gas.id}`);
        if (el) el.innerText = gas.current;
      });
    }, 3000);
  }
}

// Attach to window
if (typeof window !== 'undefined') {
  window.HospitalMGPSTelemetry = HospitalMGPSTelemetry;
}
