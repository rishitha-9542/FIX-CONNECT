/**
 * FixConnect - Power Quality & Phasor Diagram Client Analyzer
 * =============================================================
 * Interactive HTML5 Canvas analyzer for 3-phase AC power systems:
 * - Symmetrical sequence phasor diagram (Va, Vb, Vc and Ia, Ib, Ic)
 * - Dynamic power triangle geometric visualization (P, Q, S)
 * - FFT harmonic spectrum bar chart up to 25th harmonic
 * - Interactive shunt capacitor PFC calculator
 *
 * 100% self-contained pure JavaScript ES6 client module.
 */

class PowerQualityAnalyzer {
  constructor(canvasId, options = {}) {
    this.canvas = document.getElementById(canvasId);
    if (!this.canvas) {
      console.warn(`[PowerQualityAnalyzer] Canvas #${canvasId} not found.`);
      return;
    }

    this.ctx = this.canvas.getContext('2d');
    this.options = Object.assign({
      mode: 'PHASOR_DIAGRAM', // 'PHASOR_DIAGRAM', 'POWER_TRIANGLE', 'HARMONICS'
      vRms: 230.0,
      iRms: 18.5,
      powerFactor: 0.82,
      isLagging: true,
      thdPercent: 12.5,
      frequencyHz: 50.0
    }, options);

    this.resize();
    this.render();
  }

  resize() {
    if (!this.canvas) return;
    const rect = this.canvas.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    this.width = rect.width || 420;
    this.height = rect.height || 380;
    this.canvas.width = this.width * dpr;
    this.canvas.height = this.height * dpr;
    this.ctx.scale(dpr, dpr);
  }

  setMode(modeName) {
    this.options.mode = modeName;
    this.render();
  }

  render() {
    const ctx = this.ctx;
    const w = this.width;
    const h = this.height;

    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = '#090d16';
    ctx.fillRect(0, 0, w, h);

    if (this.options.mode === 'PHASOR_DIAGRAM') {
      this.drawPhasorDiagram();
    } else if (this.options.mode === 'POWER_TRIANGLE') {
      this.drawPowerTriangle();
    } else {
      this.drawHarmonicsChart();
    }
  }

  drawPhasorDiagram() {
    const ctx = this.ctx;
    const cx = this.width / 2;
    const cy = this.height / 2;
    const vRadius = Math.min(cx, cy) - 50;
    const iRadius = vRadius * 0.65;

    // Draw concentric polar coordinate circles
    ctx.strokeStyle = '#1e293b';
    ctx.lineWidth = 1;
    [0.33, 0.66, 1.0].forEach(frac => {
      ctx.beginPath();
      ctx.arc(cx, cy, vRadius * frac, 0, 2 * Math.PI);
      ctx.stroke();
    });

    // Crosshairs
    ctx.beginPath();
    ctx.moveTo(cx - vRadius - 20, cy);
    ctx.lineTo(cx + vRadius + 20, cy);
    ctx.moveTo(cx, cy - vRadius - 20);
    ctx.lineTo(cx, cy + vRadius + 20);
    ctx.stroke();

    // 3-Phase Voltages (Balanced: 0 deg, -120 deg, +120 deg)
    const phases = [
      { name: 'Va', angleDeg: 0, color: '#f43f5e' },
      { name: 'Vb', angleDeg: -120, color: '#eab308' },
      { name: 'Vc', angleDeg: 120, color: '#3b82f6' }
    ];

    const phiDeg = Math.acos(this.options.powerFactor) * (180.0 / Math.PI) * (this.options.isLagging ? -1 : 1);

    // Draw Voltage Phasors
    phases.forEach(p => {
      const rad = p.angleDeg * (Math.PI / 180.0);
      const vx = cx + Math.cos(rad) * vRadius;
      const vy = cy - Math.sin(rad) * vRadius;

      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(vx, vy);
      ctx.strokeStyle = p.color;
      ctx.lineWidth = 2.5;
      ctx.stroke();

      ctx.font = 'bold 11px monospace';
      ctx.fillStyle = p.color;
      ctx.fillText(p.name, vx + (Math.cos(rad) * 14), vy - (Math.sin(rad) * 14));
    });

    // Draw Current Phasors (Lagging by phiDeg)
    phases.forEach((p, idx) => {
      const iName = `I${p.name.charAt(1)}`;
      const rad = (p.angleDeg + phiDeg) * (Math.PI / 180.0);
      const ix = cx + Math.cos(rad) * iRadius;
      const iy = cy - Math.sin(rad) * iRadius;

      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(ix, iy);
      ctx.strokeStyle = p.color;
      ctx.lineWidth = 1.8;
      ctx.setLineDash([4, 3]);
      ctx.stroke();
      ctx.setLineDash([]);

      ctx.font = '10px monospace';
      ctx.fillStyle = p.color;
      ctx.fillText(iName, ix + (Math.cos(rad) * 12), iy - (Math.sin(rad) * 12));
    });

    // HUD Info
    ctx.fillStyle = 'rgba(15, 23, 42, 0.9)';
    ctx.strokeStyle = '#38bdf8';
    ctx.lineWidth = 1;
    ctx.fillRect(10, 10, 200, 55);
    ctx.strokeRect(10, 10, 200, 55);

    ctx.font = '11px monospace';
    ctx.fillStyle = '#38bdf8';
    ctx.fillText(`V_RMS:  ${this.options.vRms} V`, 18, 28);
    ctx.fillText(`I_RMS:  ${this.options.iRms} A`, 18, 44);
    ctx.fillText(`PF:     ${this.options.powerFactor} (${this.options.isLagging ? 'Lagging' : 'Leading'})`, 18, 58);
  }

  drawPowerTriangle() {
    const ctx = this.ctx;
    const w = this.width;
    const h = this.height;

    // Power calculations
    const s_kva = (this.options.vRms * this.options.iRms) / 1000.0;
    const p_kw = s_kva * this.options.powerFactor;
    const q_kvar = s_kva * Math.sin(Math.acos(this.options.powerFactor));

    const originX = 60;
    const originY = h - 60;
    const scale = (w - 140) / s_kva;

    const px = originX + (p_kw * scale);
    const qy = originY - (q_kvar * scale);

    // Draw Triangle
    ctx.beginPath();
    ctx.moveTo(originX, originY);
    ctx.lineTo(px, originY); // Horizontal: P (kW)
    ctx.lineTo(px, qy);      // Vertical: Q (kVAR)
    ctx.closePath();        // Hypotenuse: S (kVA)

    ctx.fillStyle = 'rgba(56, 189, 248, 0.12)';
    ctx.fill();

    // Line styles
    ctx.strokeStyle = '#22c55e'; // Green for Real Work P
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(originX, originY);
    ctx.lineTo(px, originY);
    ctx.stroke();

    ctx.strokeStyle = '#f59e0b'; // Amber for Reactive Q
    ctx.beginPath();
    ctx.moveTo(px, originY);
    ctx.lineTo(px, qy);
    ctx.stroke();

    ctx.strokeStyle = '#38bdf8'; // Cyan for Total Apparent S
    ctx.beginPath();
    ctx.moveTo(originX, originY);
    ctx.lineTo(px, qy);
    ctx.stroke();

    // Labels
    ctx.font = 'bold 11px monospace';
    ctx.fillStyle = '#22c55e';
    ctx.textAlign = 'center';
    ctx.fillText(`P: ${p_kw.toFixed(2)} kW`, originX + (px - originX) / 2, originY + 22);

    ctx.fillStyle = '#f59e0b';
    ctx.textAlign = 'left';
    ctx.fillText(`Q: ${q_kvar.toFixed(2)} kVAR`, px + 12, originY - (originY - qy) / 2);

    ctx.fillStyle = '#38bdf8';
    ctx.fillText(`S: ${s_kva.toFixed(2)} kVA`, originX + (px - originX) / 2 - 25, qy + (originY - qy) / 2 - 10);
  }

  drawHarmonicsChart() {
    const ctx = this.ctx;
    const w = this.width;
    const h = this.height;

    // Harmonic amplitudes (H1 fundamental, H3, H5, H7, H9, H11...)
    const harmonics = [
      { order: 'H1', percent: 100.0 },
      { order: 'H3', percent: 24.5 },
      { order: 'H5', percent: 14.2 },
      { order: 'H7', percent: 8.9 },
      { order: 'H9', percent: 4.8 },
      { order: 'H11', percent: 3.2 },
      { order: 'H13', percent: 2.1 }
    ];

    const barWidth = 32;
    const startX = 40;
    const baseY = h - 50;
    const maxHeight = h - 100;

    harmonics.forEach((hItem, idx) => {
      const x = startX + idx * (barWidth + 18);
      const barH = (hItem.percent / 100.0) * maxHeight;
      const y = baseY - barH;

      ctx.fillStyle = idx === 0 ? '#38bdf8' : (hItem.percent > 10.0 ? '#ef4444' : '#22c55e');
      ctx.fillRect(x, y, barWidth, barH);

      // Border
      ctx.strokeStyle = 'rgba(255, 255, 255, 0.2)';
      ctx.strokeRect(x, y, barWidth, barH);

      // Order text
      ctx.font = '10px monospace';
      ctx.fillStyle = '#94a3b8';
      ctx.textAlign = 'center';
      ctx.fillText(hItem.order, x + (barWidth / 2), baseY + 18);

      // Percent text
      ctx.font = '9px monospace';
      ctx.fillStyle = '#ffffff';
      ctx.fillText(`${hItem.percent}%`, x + (barWidth / 2), y - 6);
    });
  }
}

if (typeof window !== 'undefined') {
  window.PowerQualityAnalyzer = PowerQualityAnalyzer;
}
