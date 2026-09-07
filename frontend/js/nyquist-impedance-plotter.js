/**
 * FixConnect Electrochemical Impedance Spectroscopy (EIS) Nyquist Plotter
 * ======================================================================
 * Interactive canvas tool for field technicians evaluating battery and UPS
 * electrochemical degradation, internal resistance, and charge transfer kinetics.
 */

class NyquistImpedancePlotter {
  constructor(canvasId, options = {}) {
    this.canvas = document.getElementById(canvasId);
    if (!this.canvas) return;
    this.ctx = this.canvas.getContext('2d');

    // Default Randles Circuit Parameters (Ohms, Farads, etc.)
    this.params = {
      rSolution: options.rSolution || 0.015,       // R_s (Ohms)
      rChargeTransfer: options.rChargeTransfer || 0.045, // R_ct (Ohms)
      cpeQ: options.cpeQ || 2.5,                   // CPE magnitude
      alpha: options.alpha || 0.88,                // Dispersion angle
      warburgSigma: options.warburgSigma || 0.008, // Warburg coefficient
      freqStart: 0.01,                             // Hz
      freqEnd: 20000.0                             // Hz
    };

    this.points = [];
    this.hoverPoint = null;
    this.generateCurve();
    this.bindEvents();
    this.render();
  }

  updateParameters(newParams) {
    Object.assign(this.params, newParams);
    this.generateCurve();
    this.render();
  }

  generateCurve() {
    this.points = [];
    const decades = Math.log10(this.params.freqEnd / this.params.freqStart);
    const totalSteps = 60;

    for (let i = 0; i <= totalSteps; i++) {
      const exp = Math.log10(this.params.freqStart) + (i / totalSteps) * decades;
      const freq = Math.pow(10, exp);
      const w = 2.0 * Math.PI * freq;

      // Warburg diffusion: Z_w = sigma / sqrt(w) * (1 - j)
      const wFactor = this.params.warburgSigma / Math.sqrt(w);
      const zwReal = wFactor;
      const zwImag = -wFactor;

      // Faradaic branch: R_ct + Z_w
      const zfReal = this.params.rChargeTransfer + zwReal;
      const zfImag = zwImag;

      // Invert to admittance: Y_f = 1 / Z_faradaic
      const fDenom = zfReal * zfReal + zfImag * zfImag;
      const yfReal = zfReal / fDenom;
      const yfImag = -zfImag / fDenom;

      // CPE admittance: Y_cpe = Q * w^alpha * (cos(alpha * pi/2) + j * sin(alpha * pi/2))
      const theta = this.params.alpha * (Math.PI / 2.0);
      const qFactor = this.params.cpeQ * Math.pow(w, this.params.alpha);
      const ycpeReal = qFactor * Math.cos(theta);
      const ycpeImag = qFactor * Math.sin(theta);

      // Total interface admittance
      const yTotalReal = yfReal + ycpeReal;
      const yTotalImag = yfImag + ycpeImag;

      // Invert back to interface impedance
      const iDenom = yTotalReal * yTotalReal + yTotalImag * yTotalImag;
      const zIntReal = yTotalReal / iDenom;
      const zIntImag = -yTotalImag / iDenom;

      // Total cell impedance: Z = R_s + Z_interface
      const zReal = this.params.rSolution + zIntReal;
      const zImag = zIntImag;
      const minusZImag = -zImag;

      this.points.push({
        freq: freq,
        zReal: zReal,
        zImag: zImag,
        minusZImag: minusZImag
      });
    }
  }

  bindEvents() {
    this.canvas.addEventListener('mousemove', e => {
      const rect = this.canvas.getBoundingClientRect();
      const mouseX = e.clientX - rect.left;
      const mouseY = e.clientY - rect.top;

      let closest = null;
      let minDistance = 15.0; // Hit-test radius

      this.points.forEach(pt => {
        const sx = this.screenX(pt.zReal);
        const sy = this.screenY(pt.minusZImag);
        const dist = Math.hypot(mouseX - sx, mouseY - sy);
        if (dist < minDistance) {
          minDistance = dist;
          closest = pt;
        }
      });

      if (this.hoverPoint !== closest) {
        this.hoverPoint = closest;
        this.render();
      }
    });

    this.canvas.addEventListener('mouseleave', () => {
      if (this.hoverPoint) {
        this.hoverPoint = null;
        this.render();
      }
    });
  }

  getBounds() {
    let maxReal = 0.08;
    let maxImag = 0.04;

    this.points.forEach(pt => {
      if (pt.zReal > maxReal) maxReal = pt.zReal;
      if (pt.minusZImag > maxImag) maxImag = pt.minusZImag;
    });

    return {
      minReal: 0.0,
      maxReal: maxReal * 1.15,
      minImag: 0.0,
      maxImag: maxImag * 1.2
    };
  }

  screenX(zReal) {
    const pad = 60;
    const w = this.canvas.width - pad - 20;
    const bounds = this.getBounds();
    return pad + ((zReal - bounds.minReal) / (bounds.maxReal - bounds.minReal)) * w;
  }

  screenY(minusZImag) {
    const padBottom = 40;
    const padTop = 20;
    const h = this.canvas.height - padBottom - padTop;
    const bounds = this.getBounds();
    return padTop + h - ((minusZImag - bounds.minImag) / (bounds.maxImag - bounds.minImag)) * h;
  }

  render() {
    const ctx = this.ctx;
    const canvas = this.canvas;
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    const padLeft = 60;
    const padRight = 20;
    const padTop = 20;
    const padBottom = 40;
    const w = canvas.width - padLeft - padRight;
    const h = canvas.height - padBottom - padTop;
    const bounds = this.getBounds();

    // Background Grid
    ctx.strokeStyle = '#1e293b';
    ctx.lineWidth = 1;
    ctx.beginPath();
    const xSteps = 5;
    for (let i = 0; i <= xSteps; i++) {
      const val = bounds.minReal + (i / xSteps) * (bounds.maxReal - bounds.minReal);
      const x = this.screenX(val);
      ctx.moveTo(x, padTop);
      ctx.lineTo(x, padTop + h);

      ctx.fillStyle = '#64748b';
      ctx.font = '10px monospace';
      ctx.fillText(`${(val * 1000).toFixed(0)}mΩ`, x - 12, canvas.height - 15);
    }

    const ySteps = 4;
    for (let i = 0; i <= ySteps; i++) {
      const val = bounds.minImag + (i / ySteps) * (bounds.maxImag - bounds.minImag);
      const y = this.screenY(val);
      ctx.moveTo(padLeft, y);
      ctx.lineTo(canvas.width - padRight, y);

      ctx.fillStyle = '#64748b';
      ctx.font = '10px monospace';
      ctx.fillText(`${(val * 1000).toFixed(0)}mΩ`, 12, y + 3);
    }
    ctx.stroke();

    // Axes
    ctx.strokeStyle = '#475569';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(padLeft, padTop);
    ctx.lineTo(padLeft, padTop + h);
    ctx.lineTo(padLeft + w, padTop + h);
    ctx.stroke();

    // Axis Titles
    ctx.fillStyle = '#94a3b8';
    ctx.font = '11px sans-serif';
    ctx.fillText("Real Impedance Z' (Re)", canvas.width / 2 - 30, canvas.height - 4);

    ctx.save();
    ctx.translate(14, canvas.height / 2 + 30);
    ctx.rotate(-Math.PI / 2);
    ctx.fillText("-Imaginary Impedance -Z'' (Im)", 0, 0);
    ctx.restore();

    // Draw Nyquist Arc
    ctx.strokeStyle = '#38bdf8';
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    this.points.forEach((pt, idx) => {
      const x = this.screenX(pt.zReal);
      const y = this.screenY(pt.minusZImag);
      if (idx === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.stroke();

    // Draw Points
    this.points.forEach(pt => {
      const x = this.screenX(pt.zReal);
      const y = this.screenY(pt.minusZImag);
      ctx.beginPath();
      ctx.arc(x, y, 2.5, 0, Math.PI * 2);
      ctx.fillStyle = '#0284c7';
      ctx.fill();
    });

    // Annotate Bulk Solution Resistance (R_s)
    const rsX = this.screenX(this.params.rSolution);
    const rsY = this.screenY(0);
    ctx.beginPath();
    ctx.arc(rsX, rsY, 5, 0, Math.PI * 2);
    ctx.fillStyle = '#10b981';
    ctx.fill();
    ctx.fillStyle = '#34d399';
    ctx.font = '10px sans-serif';
    ctx.fillText(`R_s: ${(this.params.rSolution * 1000).toFixed(1)}mΩ`, rsX + 6, rsY - 8);

    // Annotate Hover Point Tooltip
    if (this.hoverPoint) {
      const hx = this.screenX(this.hoverPoint.zReal);
      const hy = this.screenY(this.hoverPoint.minusZImag);

      ctx.beginPath();
      ctx.arc(hx, hy, 6, 0, Math.PI * 2);
      ctx.fillStyle = '#fbbf24';
      ctx.fill();

      // Tooltip box
      const tipText = `${this.hoverPoint.freq < 1 ? this.hoverPoint.freq.toFixed(3) : this.hoverPoint.freq.toFixed(1)} Hz | Z': ${(this.hoverPoint.zReal * 1000).toFixed(1)}mΩ | -Z'': ${(this.hoverPoint.minusZImag * 1000).toFixed(1)}mΩ`;
      ctx.font = '11px monospace';
      const textWidth = ctx.measureText(tipText).width;

      ctx.fillStyle = 'rgba(15, 23, 42, 0.9)';
      ctx.fillRect(hx - textWidth / 2 - 8, hy - 32, textWidth + 16, 24);
      ctx.strokeStyle = '#fbbf24';
      ctx.strokeRect(hx - textWidth / 2 - 8, hy - 32, textWidth + 16, 24);

      ctx.fillStyle = '#f8fafc';
      ctx.fillText(tipText, hx - textWidth / 2, hy - 16);
    }
  }
}

// Attach to window
if (typeof window !== 'undefined') {
  window.NyquistImpedancePlotter = NyquistImpedancePlotter;
}
