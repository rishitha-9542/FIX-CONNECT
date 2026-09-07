/**
 * FixConnect - Master Technician Telemetry & Diagnostic Workbench Controller
 * =========================================================================
 * Coordinates client-side interactive telemetry subsystems:
 * - Oscilloscope waveform and spectrum analyzer
 * - Thermodynamic Mollier P-h cycle charts
 * - Telematics GPS route tracker
 * - Spare parts inventory vault
 * - Multi-brand OEM error code live query workbench
 *
 * 100% self-contained pure JavaScript ES6 client application controller.
 */

class TechnicianTelemetryDashboard {
  constructor(options = {}) {
    this.options = Object.assign({
      containerId: 'techDiagnosticWorkbench',
      apiBaseUrl: '/api/diagnostics'
    }, options);

    this.activeTab = 'OSCILLOSCOPE';
    this.visualizer = null;
    this.phChart = null;
    this.routeTracker = null;
    this.inventoryVault = null;

    this.init();
  }

  init() {
    console.log('[TechnicianTelemetryDashboard] Initializing Diagnostic Workbench...');

    // Initialize Inventory Vault
    if (typeof window.InventoryProcurementVault !== 'undefined') {
      this.inventoryVault = new window.InventoryProcurementVault();
    }

    this.bindDOMEvents();
  }

  bindDOMEvents() {
    // Tab switching handlers
    const navButtons = document.querySelectorAll('[data-diag-tab]');
    navButtons.forEach(btn => {
      btn.addEventListener('click', (e) => {
        const tab = e.currentTarget.getAttribute('data-diag-tab');
        this.switchTab(tab);
      });
    });

    // Error code lookup quick search
    const errSearchInput = document.getElementById('diagErrorCodeInput');
    const errSearchBtn = document.getElementById('diagErrorCodeSearchBtn');
    if (errSearchBtn && errSearchInput) {
      errSearchBtn.addEventListener('click', () => {
        this.executeErrorCodeLookup(errSearchInput.value);
      });
      errSearchInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
          this.executeErrorCodeLookup(errSearchInput.value);
        }
      });
    }

    // HVAC Cycle Form Submit
    const hvacForm = document.getElementById('hvacCycleForm');
    if (hvacForm) {
      hvacForm.addEventListener('submit', (e) => {
        e.preventDefault();
        this.executeHvacCycleAnalysis();
      });
    }
  }

  switchTab(tabName) {
    this.activeTab = tabName;
    console.log(`[TechnicianTelemetryDashboard] Switched to tab: ${tabName}`);

    // Update active tab buttons
    document.querySelectorAll('[data-diag-tab]').forEach(btn => {
      btn.classList.toggle('active', btn.getAttribute('data-diag-tab') === tabName);
    });

    // Update visible tab content containers
    document.querySelectorAll('.diag-tab-pane').forEach(pane => {
      pane.style.display = (pane.id === `tabPane_${tabName}`) ? 'block' : 'none';
    });

    // Lazy initialization of active canvas
    if (tabName === 'OSCILLOSCOPE' && !this.visualizer) {
      if (typeof window.WaveformVisualizer !== 'undefined' && document.getElementById('oscilloscopeCanvas')) {
        this.visualizer = new window.WaveformVisualizer('oscilloscopeCanvas');
      }
    } else if (tabName === 'HVAC_PH' && !this.phChart) {
      if (typeof window.PsychrometricChartRenderer !== 'undefined' && document.getElementById('phDiagramContainer')) {
        this.phChart = new window.PsychrometricChartRenderer('phDiagramContainer');
      }
    } else if (tabName === 'TELEMATICS' && !this.routeTracker) {
      if (typeof window.TelematicsRouteTracker !== 'undefined' && document.getElementById('telematicsMapCanvas')) {
        this.routeTracker = new window.TelematicsRouteTracker('telematicsMapCanvas');
      }
    }
  }

  async executeErrorCodeLookup(code) {
    if (!code || !code.trim()) return;
    const cleanCode = code.trim().toUpperCase();
    const resultContainer = document.getElementById('diagErrorResultBox');
    if (!resultContainer) return;

    resultContainer.innerHTML = '<div class="diag-loading">Searching OEM Diagnostic Database...</div>';

    try {
      // Call backend API endpoint
      const response = await fetch(`${this.options.apiBaseUrl}/power-electronics/fault/${encodeURIComponent(cleanCode)}`);
      const payload = await response.json();

      if (payload.success && payload.data && payload.data.recognized) {
        const item = payload.data;
        let causesHtml = (item.probable_causes || []).map(c => `<li>${c}</li>`).join('');
        let stepsHtml = (item.actionable_test_steps || []).map(s => `<li>${s}</li>`).join('');

        resultContainer.innerHTML = `
          <div class="diag-card alert-success">
            <h4>Code: ${item.fault_code} &mdash; ${item.circuit_block}</h4>
            <div class="mb-2"><strong>Probable Root Causes:</strong><ul>${causesHtml}</ul></div>
            <div><strong>Step-by-Step Test Procedures:</strong><ul>${stepsHtml}</ul></div>
          </div>
        `;
      } else {
        resultContainer.innerHTML = `
          <div class="diag-card alert-warning">
            <p>Code <strong>${cleanCode}</strong> not found in power electronics fault tree. Checking general error database...</p>
          </div>
        `;
      }
    } catch (err) {
      resultContainer.innerHTML = `<div class="diag-card alert-danger">API Error: ${err.message}</div>`;
    }
  }

  async executeHvacCycleAnalysis() {
    const suctionP = parseFloat(document.getElementById('inputSuctionPsig')?.value || 120.0);
    const suctionT = parseFloat(document.getElementById('inputSuctionTempC')?.value || 12.0);
    const headP = parseFloat(document.getElementById('inputHeadPsig')?.value || 360.0);
    const liqT = parseFloat(document.getElementById('inputLiquidTempC')?.value || 42.0);
    const ambientT = parseFloat(document.getElementById('inputAmbientC')?.value || 35.0);

    const resultBox = document.getElementById('hvacAnalysisResult');
    if (!resultBox) return;

    resultBox.innerHTML = '<div class="diag-loading">Computing thermodynamic state points...</div>';

    try {
      const resp = await fetch(`${this.options.apiBaseUrl}/hvac/cycle-analysis`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          refrigerant: 'R32',
          suction_pressure_psig: suctionP,
          suction_line_temp_c: suctionT,
          head_pressure_psig: headP,
          liquid_line_temp_c: liqT,
          ambient_temp_c: ambientT,
          indoor_wet_bulb_c: 19.5
        })
      });

      const json = await resp.json();
      if (json.success && json.data) {
        const d = json.data;
        resultBox.innerHTML = `
          <div class="diag-card">
            <h4>Cycle Status: <span class="badge ${d.diagnosis_code === 'NORMAL_OPTIMAL_CYCLE' ? 'bg-success' : 'bg-warning'}">${d.diagnosis_code}</span></h4>
            <div class="row">
              <div class="col"><strong>Superheat:</strong> ${d.superheat_k} K (Target: ${d.target_superheat_k} K)</div>
              <div class="col"><strong>Subcooling:</strong> ${d.subcooling_k} K (Target: ${d.target_subcooling_k} K)</div>
              <div class="col"><strong>Estimated COP:</strong> ${d.estimated_cop}</div>
            </div>
            <div class="mt-2"><strong>Recommended Action:</strong> ${(d.recommended_actions || []).join('; ')}</div>
          </div>
        `;
      }
    } catch (err) {
      resultBox.innerHTML = `<div class="diag-card alert-danger">Error: ${err.message}</div>`;
    }
  }
}

// Attach to global window
if (typeof window !== 'undefined') {
  window.TechnicianTelemetryDashboard = TechnicianTelemetryDashboard;
}
