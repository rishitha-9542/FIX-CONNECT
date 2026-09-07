/**
 * FixConnect - High-Voltage Battery Pack & EV Telematics Analyzer
 * ===============================================================
 * Client-side canvas visualizer for multi-cell series battery management systems (BMS):
 * - 96S / 16S cell voltage dispersion heatmap
 * - Delta-V maximum spread caliper
 * - Active cell balancing bleed indicators
 * - Thermal thermistor map across battery modules
 *
 * 100% self-contained pure JavaScript ES6 client module.
 */

class EVBatteryPackAnalyzer {
  constructor(canvasId, options = {}) {
    this.canvas = document.getElementById(canvasId);
    if (!this.canvas) {
      console.warn(`[EVBatteryPackAnalyzer] Canvas #${canvasId} not found.`);
      return;
    }

    this.ctx = this.canvas.getContext('2d');
    this.options = Object.assign({
      cellCount: 96, // Standard 96S configuration (approx 350V-400V DC)
      nominalVoltage: 3.65,
      minVoltage: 3.00,
      maxVoltage: 4.20,
      columns: 16,
      rows: 6,
      cellSpacing: 4,
      showValues: true
    }, options);

    this.cells = [];
    this.initSyntheticCells();
    this.resize();
    this.render();
  }

  initSyntheticCells() {
    this.cells = [];
    const baseVoltage = 3.820; // Nominal middle state of charge
    for (let i = 0; i < this.options.cellCount; i++) {
      // Add slight microvolt variations
      const noise = (Math.sin(i * 1.5) * 0.015) + (Math.cos(i * 0.7) * 0.010);
      // Introduce an artificial weak cell at index 42 to demonstrate diagnostics
      const anomaly = (i === 42) ? -0.180 : 0.0;
      const v = baseVoltage + noise + anomaly;

      this.cells.push({
        id: i + 1,
        voltage: Number(v.toFixed(3)),
        internalResistanceMilliOhm: Number((1.2 + Math.abs(Math.sin(i) * 0.3)).toFixed(2)),
        tempCelsius: Number((32.0 + Math.sin(i * 0.4) * 2.5).toFixed(1)),
        isBalancingActive: (v > 3.830)
      });
    }
  }

  resize() {
    if (!this.canvas) return;
    const rect = this.canvas.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    this.width = rect.width || 620;
    this.height = rect.height || 360;
    this.canvas.width = this.width * dpr;
    this.canvas.height = this.height * dpr;
    this.ctx.scale(dpr, dpr);
  }

  calculatePackStatistics() {
    const voltages = this.cells.map(c => c.voltage);
    const minV = Math.min(...voltages);
    const maxV = Math.max(...voltages);
    const totalV = voltages.reduce((a, b) => a + b, 0);
    const avgV = totalV / voltages.length;
    const deltaV_mV = (maxV - minV) * 1000.0;

    const minCellIndex = voltages.indexOf(minV) + 1;
    const maxCellIndex = voltages.indexOf(maxV) + 1;

    let balanceHealth = 'EXCELLENT_BALANCED';
    if (deltaV_mV > 100.0) balanceHealth = 'CRITICAL_CELL_IMBALANCE_DEGRADED';
    else if (deltaV_mV > 40.0) balanceHealth = 'MODERATE_DRIFT_BALANCING_REQUIRED';

    return {
      totalPackVoltage: Number(totalV.toFixed(1)),
      averageCellVoltage: Number(avgV.toFixed(3)),
      minCellVoltage: minV,
      minCellId: minCellIndex,
      maxCellVoltage: maxV,
      maxCellId: maxCellIndex,
      deltaVoltageMilliVolts: Number(deltaV_mV.toFixed(1)),
      healthGrade: balanceHealth
    };
  }

  getCellColor(voltage) {
    // Heatmap color interpolation:
    // Low voltage (depleted / weak): Red / Amber
    // Nominal: Blue / Cyan
    // High voltage (fully charged): Green
    if (voltage < 3.70) return '#ef4444'; // Red (weak cell)
    if (voltage < 3.78) return '#f59e0b'; // Amber
    if (voltage < 3.82) return '#0284c7'; // Deep Sky Blue
    if (voltage < 3.84) return '#38bdf8'; // Light Cyan
    return '#10b981'; // Emerald Green
  }

  render() {
    const ctx = this.ctx;
    const w = this.width;
    const h = this.height;

    ctx.clearRect(0, 0, w, h);

    // Background
    ctx.fillStyle = '#090d16';
    ctx.fillRect(0, 0, w, h);

    const stats = this.calculatePackStatistics();

    // Top Header HUD Bar
    ctx.fillStyle = 'rgba(15, 23, 42, 0.9)';
    ctx.strokeStyle = '#1e293b';
    ctx.lineWidth = 1;
    ctx.fillRect(10, 10, w - 20, 50);
    ctx.strokeRect(10, 10, w - 20, 50);

    ctx.font = 'bold 12px monospace';
    ctx.fillStyle = '#38bdf8';
    ctx.fillText(`PACK: ${stats.totalPackVoltage}V DC`, 25, 32);

    ctx.font = '11px monospace';
    ctx.fillStyle = '#94a3b8';
    ctx.fillText(`Avg: ${stats.averageCellVoltage}V`, 160, 32);

    ctx.fillStyle = stats.deltaVoltageMilliVolts > 50 ? '#f43f5e' : '#10b981';
    ctx.fillText(`ΔV Spread: ${stats.deltaVoltageMilliVolts} mV`, 270, 32);

    ctx.fillStyle = '#fbbf24';
    ctx.fillText(`Min Cell: #${stats.minCellId} (${stats.minCellVoltage}V)`, 430, 32);

    ctx.font = '10px monospace';
    ctx.fillStyle = stats.healthGrade.startsWith('CRITICAL') ? '#ef4444' : '#22c55e';
    ctx.fillText(`Status: ${stats.healthGrade}`, 25, 50);

    // Grid Layout for Cells
    const gridStartX = 15;
    const gridStartY = 75;
    const availableW = w - 30;
    const availableH = h - 90;

    const cols = this.options.columns;
    const rows = this.options.rows;
    const spacing = this.options.cellSpacing;

    const cellW = (availableW - (cols - 1) * spacing) / cols;
    const cellH = (availableH - (rows - 1) * spacing) / rows;

    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const cellIndex = (r * cols) + c;
        if (cellIndex >= this.cells.length) break;

        const cell = this.cells[cellIndex];
        const x = gridStartX + c * (cellW + spacing);
        const y = gridStartY + r * (cellH + spacing);

        // Draw Cell Body
        ctx.fillStyle = this.getCellColor(cell.voltage);
        ctx.fillRect(x, y, cellW, cellH);

        // Border highlighting
        ctx.strokeStyle = (cell.id === stats.minCellId) ? '#ffffff' : 'rgba(255, 255, 255, 0.15)';
        ctx.lineWidth = (cell.id === stats.minCellId) ? 2 : 1;
        ctx.strokeRect(x, y, cellW, cellH);

        // Active balancing indicator (tiny white circle top right)
        if (cell.isBalancingActive) {
          ctx.beginPath();
          ctx.arc(x + cellW - 4, y + 4, 2.5, 0, 2 * Math.PI);
          ctx.fillStyle = '#ffffff';
          ctx.fill();
        }

        // Cell number text
        if (cellW > 25) {
          ctx.font = '8px sans-serif';
          ctx.fillStyle = 'rgba(255, 255, 255, 0.9)';
          ctx.textAlign = 'center';
          ctx.fillText(`C${cell.id}`, x + (cellW / 2), y + 10);
          ctx.font = '7px monospace';
          ctx.fillText(`${cell.voltage}`, x + (cellW / 2), y + cellH - 4);
        }
      }
    }
  }
}

if (typeof window !== 'undefined') {
  window.EVBatteryPackAnalyzer = EVBatteryPackAnalyzer;
}
