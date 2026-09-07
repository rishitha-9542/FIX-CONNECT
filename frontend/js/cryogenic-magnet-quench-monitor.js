/**
 * FixConnect Superconducting MRI Magnet Cryogenics & Quench Monitor
 * =================================================================
 * Interactive engineering console for medical equipment field service engineers.
 * Monitors Liquid Helium (LHe 4.2K) level, 40K radiation shield, cryocooler compressor,
 * and emergency quench detection bridge.
 */

class CryogenicMagnetQuenchMonitor {
  constructor(containerId) {
    this.container = document.getElementById(containerId);
    if (!this.container) return;

    this.heliumPct = 76.5;
    this.stage1TempK = 42.1;
    this.stage2TempK = 4.18;
    this.vesselPressureMbar = 1045;
    this.bridgeVoltageMv = 1.2;
    this.isQuenched = false;

    this.render();
    this.bindEvents();
    this.startTelemetryLoop();
  }

  render() {
    const statusBg = this.isQuenched ? '#991b1b' : '#065f46';
    const statusText = this.isQuenched ? 'EMERGENCY QUENCH TRIGGERED' : 'SUPERCONDUCTING STABLE (3.0T)';

    this.container.innerHTML = `
      <div class="cryo-monitor-wrapper" style="background:#0f172a; color:#f8fafc; border-radius:12px; padding:20px; font-family:system-ui,-apple-system,sans-serif;">
        <!-- Header -->
        <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid #1e293b; padding-bottom:14px; margin-bottom:16px;">
          <div>
            <h2 style="margin:0; font-size:1.3rem; color:#a855f7; display:flex; align-items:center; gap:8px;">
              <span>🧲</span> Superconducting MRI Magnet & Cryocooler Telemetry
            </h2>
            <p style="margin:4px 0 0 0; color:#94a3b8; font-size:0.85rem;">
              Liquid Helium (4.2K) Cryostat, 40K Radiation Shield & Quench Detection System (QDS)
            </p>
          </div>
          <div style="display:flex; gap:10px; align-items:center;">
            <span style="background:${statusBg}; color:#f8fafc; font-size:0.75rem; font-weight:700; padding:4px 10px; border-radius:4px;">
              ${statusText}
            </span>
            <button id="cryoSimQuenchBtn" style="background:#dc2626; color:#fff; border:none; border-radius:6px; padding:6px 12px; font-weight:600; cursor:pointer; font-size:0.8rem;">
              ⚠️ Test Quench Alarm
            </button>
          </div>
        </div>

        <!-- Telemetry Gauges Grid -->
        <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap:14px; margin-bottom:20px;">
          <!-- Helium Level -->
          <div style="background:#1e293b; border-radius:10px; padding:14px; border:1px solid #334155;">
            <span style="color:#94a3b8; font-size:0.75rem; font-weight:700; text-transform:uppercase;">Liquid Helium (LHe)</span>
            <div style="display:flex; align-items:baseline; gap:6px; margin:8px 0;">
              <span id="cryoHeLevelVal" style="font-size:1.8rem; font-weight:800; color:#38bdf8; font-family:monospace;">
                ${this.heliumPct.toFixed(1)}%
              </span>
              <span style="color:#94a3b8; font-size:0.85rem;">(~1377 L)</span>
            </div>
            <div style="background:#0f172a; height:6px; border-radius:3px; overflow:hidden;">
              <div id="cryoHeProgress" style="background:#38bdf8; width:${this.heliumPct}%; height:100%;"></div>
            </div>
          </div>

          <!-- Vessel Pressure -->
          <div style="background:#1e293b; border-radius:10px; padding:14px; border:1px solid #334155;">
            <span style="color:#94a3b8; font-size:0.75rem; font-weight:700; text-transform:uppercase;">Cryostat Vessel Head</span>
            <div style="margin:8px 0;">
              <span id="cryoPressVal" style="font-size:1.8rem; font-weight:800; color:#a855f7; font-family:monospace;">
                ${this.vesselPressureMbar}
              </span>
              <span style="color:#94a3b8; font-size:0.85rem;"> mbar</span>
            </div>
            <span style="font-size:0.75rem; color:#10b981;">Relief Burst Disk: 1800 mbar</span>
          </div>

          <!-- Cold Head 2nd Stage -->
          <div style="background:#1e293b; border-radius:10px; padding:14px; border:1px solid #334155;">
            <span style="color:#94a3b8; font-size:0.75rem; font-weight:700; text-transform:uppercase;">2nd Stage Recondenser</span>
            <div style="margin:8px 0;">
              <span id="cryoStage2Val" style="font-size:1.8rem; font-weight:800; color:#34d399; font-family:monospace;">
                ${this.stage2TempK.toFixed(2)}
              </span>
              <span style="color:#94a3b8; font-size:0.85rem;"> Kelvin</span>
            </div>
            <span style="font-size:0.75rem; color:#94a3b8;">Zero Boil-off Target: &lt; 4.22K</span>
          </div>

          <!-- Quench Detection Bridge -->
          <div style="background:#1e293b; border-radius:10px; padding:14px; border:1px solid #334155;">
            <span style="color:#94a3b8; font-size:0.75rem; font-weight:700; text-transform:uppercase;">QDS Voltage Balance</span>
            <div style="margin:8px 0;">
              <span id="cryoBridgeVal" style="font-size:1.8rem; font-weight:800; color:#fbbf24; font-family:monospace;">
                ${this.bridgeVoltageMv.toFixed(1)}
              </span>
              <span style="color:#94a3b8; font-size:0.85rem;"> mV</span>
            </div>
            <span style="font-size:0.75rem; color:#94a3b8;">Trip Threshold: 100 mV</span>
          </div>
        </div>

        <!-- Compressor Diagnostics Section -->
        <div style="background:#1e293b; border-radius:10px; padding:16px; border:1px solid #334155; display:flex; justify-content:space-between; align-items:center;">
          <div>
            <h4 style="margin:0; font-size:0.95rem; color:#f8fafc;">Helium Compressor Capsule (F-50 / HC-10)</h4>
            <p style="margin:4px 0 0 0; color:#94a3b8; font-size:0.8rem;">
              Supply Pressure: 22.4 bar | Return Pressure: 6.2 bar | Chilled Water Flow: 9.2 L/min
            </p>
          </div>
          <span style="color:#34d399; font-size:0.85rem; font-weight:700;">
            ● Compressor Running (14,200 hrs)
          </span>
        </div>
      </div>
    `;
  }

  bindEvents() {
    const quenchBtn = this.container.querySelector('#cryoSimQuenchBtn');
    if (quenchBtn) {
      quenchBtn.addEventListener('click', () => {
        this.isQuenched = true;
        this.bridgeVoltageMv = 450.0;
        this.vesselPressureMbar = 2100;
        this.render();
        alert('EMERGENCY: Superconducting quench simulated. Exhaust damper opened to atmosphere.');
      });
    }
  }

  startTelemetryLoop() {
    setInterval(() => {
      if (!this.isQuenched) {
        this.bridgeVoltageMv = 1.0 + (Math.random() - 0.5) * 0.8;
        this.stage2TempK = 4.18 + (Math.random() - 0.5) * 0.02;

        const bEl = this.container.querySelector('#cryoBridgeVal');
        const sEl = this.container.querySelector('#cryoStage2Val');
        if (bEl) bEl.innerText = this.bridgeVoltageMv.toFixed(1);
        if (sEl) sEl.innerText = this.stage2TempK.toFixed(2);
      }
    }, 2000);
  }
}

// Attach to window
if (typeof window !== 'undefined') {
  window.CryogenicMagnetQuenchMonitor = CryogenicMagnetQuenchMonitor;
}
