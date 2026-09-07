/**
 * FixConnect - Refrigerant Leak Detector & Vacuum Micron Workbench
 * ================================================================
 * Interactive canvas pressure gauge dial, nitrogen holding decay leak calculator,
 * vacuum micron rise rate moisture vs leak differentiator, and bubble test simulator.
 *
 * 100% self-contained pure JavaScript ES6 client module.
 */

class RefrigerantLeakDetectorWorkbench {
  constructor(canvasId, options = {}) {
    this.canvas = document.getElementById(canvasId);
    if (!this.canvas) {
      console.warn(`[RefrigerantLeakDetectorWorkbench] Canvas #${canvasId} not found.`);
      return;
    }

    this.ctx = this.canvas.getContext('2d');
    this.options = Object.assign({
      mode: 'NITROGEN_PRESSURE_DECAY', // 'NITROGEN_PRESSURE_DECAY' or 'VACUUM_MICRON_RISE'
      maxPressurePsig: 500,
      targetHoldingPressurePsig: 350,
      currentPressurePsig: 348,
      vacuumMicrons: 480,
      ambientTempC: 32.0,
      systemVolumeLiters: 4.5
    }, options);

    this.init();
  }

  init() {
    this.resizeCanvas();
    this.render();
  }

  resizeCanvas() {
    if (!this.canvas) return;
    const rect = this.canvas.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    this.width = rect.width || 380;
    this.height = rect.height || 380;
    this.canvas.width = this.width * dpr;
    this.canvas.height = this.height * dpr;
    this.ctx.scale(dpr, dpr);
  }

  calculateLeakRateGramsPerYear(startPsig, endPsig, durationHours, systemVolumeLiters, tempC) {
    // Ideal Gas Law: P * V = n * R * T -> Delta_n = (Delta_P * V) / (R * T)
    const deltaPsi = Math.max(0.0, startPsig - endPsig);
    const deltaPa = deltaPsi * 6894.76;
    const volumeM3 = systemVolumeLiters * 1e-3;
    const tempK = tempC + 273.15;
    const rGas = 8.314; // J/(mol*K)

    // Molecular weight of dry nitrogen N2 = 28.0134 g/mol
    const molesLost = (deltaPa * volumeM3) / (rGas * tempK);
    const gramsLostInDuration = molesLost * 28.0134;

    const gramsLostPerHour = durationHours > 0 ? (gramsLostInDuration / durationHours) : 0;
    const gramsPerYear = gramsLostPerHour * 8760.0;

    // Convert equivalent leak to R-32 (MW = 52.02 g/mol)
    const r32EquivalentGramsPerYear = gramsPerYear * (52.02 / 28.0134);

    return {
      deltaPressurePsi: Number(deltaPsi.toFixed(2)),
      durationHours: durationHours,
      gramsNitrogenLost: Number(gramsLostInDuration.toFixed(3)),
      gramsPerYearEquivalentR32: Number(r32EquivalentGramsPerYear.toFixed(1)),
      severity: r32EquivalentGramsPerYear > 50.0 ? 'MAJOR_LEAK' : r32EquivalentGramsPerYear > 5.0 ? 'MICRO_LEAK' : 'TIGHT_SEALED'
    };
  }

  evaluateVacuumMicronRise(initialMicrons, micronsAfter10Min) {
    // Standard HVAC Vacuum Evaluation:
    // Evacuate to < 500 microns. Close gauge manifold valve.
    // Case A: Rises quickly (>1500 microns) and continues rising toward atmospheric pressure: Physical Hole/Leak.
    // Case B: Rises to 1000-1500 microns and levels off flat: Moisture Boiling in System (degassing).
    // Case C: Stays below 1000 microns for 10 minutes: System Dry & Leak-Free.
    const rise = micronsAfter10Min - initialMicrons;

    let diagnosis = 'PASS_SYSTEM_TIGHT_AND_DRY';
    let recommendation = 'Proceed with refrigerant charge by weight.';

    if (micronsAfter10Min > 2500) {
      diagnosis = 'FAIL_ACTIVE_PHYSICAL_ATMOSPHERIC_LEAK';
      recommendation = 'Do NOT charge gas. Pressurize with nitrogen at 350 PSI and perform soap bubble leak detection.';
    } else if (micronsAfter10Min > 1000 && rise < 600) {
      diagnosis = 'WARNING_RESIDUAL_MOISTURE_IN_CIRCUIT';
      recommendation = 'Moisture present. Break vacuum with dry nitrogen to 5 PSI, then re-evacuate to 500 microns (Triple Evacuation procedure).';
    }

    return {
      initialMicrons: initialMicrons,
      micronsAfter10Min: micronsAfter10Min,
      totalRiseMicrons: rise,
      riseRateMicronsPerMin: Number((rise / 10.0).toFixed(1)),
      diagnosis: diagnosis,
      recommendation: recommendation
    };
  }

  render() {
    const ctx = this.ctx;
    const w = this.width;
    const h = this.height;
    const centerX = w / 2;
    const centerY = h / 2;
    const radius = Math.min(centerX, centerY) - 25;

    ctx.clearRect(0, 0, w, h);

    // Gauge Outer Bezel (Dark metallic slate with brass rim)
    ctx.beginPath();
    ctx.arc(centerX, centerY, radius + 15, 0, 2 * Math.PI);
    ctx.fillStyle = '#1e293b';
    ctx.fill();

    ctx.beginPath();
    ctx.arc(centerX, centerY, radius + 12, 0, 2 * Math.PI);
    ctx.strokeStyle = '#38bdf8';
    ctx.lineWidth = 3;
    ctx.stroke();

    // Inner Dial Face
    ctx.beginPath();
    ctx.arc(centerX, centerY, radius, 0, 2 * Math.PI);
    ctx.fillStyle = '#090d16';
    ctx.fill();

    // Draw Radial Dial Ticks (from 135 deg to 405 deg / -45 deg)
    const startAngle = 0.75 * Math.PI; // 135 deg
    const endAngle = 2.25 * Math.PI;   // 405 deg
    const totalAngle = endAngle - startAngle;

    const maxVal = this.options.maxPressurePsig;
    const numMajorTicks = 10;

    for (let i = 0; i <= numMajorTicks; i++) {
      const frac = i / numMajorTicks;
      const angle = startAngle + (frac * totalAngle);

      const x1 = centerX + Math.cos(angle) * (radius - 5);
      const y1 = centerY + Math.sin(angle) * (radius - 5);
      const x2 = centerX + Math.cos(angle) * (radius - 20);
      const y2 = centerY + Math.sin(angle) * (radius - 20);

      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.lineTo(x2, y2);
      ctx.strokeStyle = (i >= 7) ? '#ef4444' : '#cbd5e1';
      ctx.lineWidth = 2.5;
      ctx.stroke();

      // Tick text numbers
      const textVal = Math.round(frac * maxVal);
      const xt = centerX + Math.cos(angle) * (radius - 35);
      const yt = centerY + Math.sin(angle) * (radius - 35);

      ctx.font = '10px monospace';
      ctx.fillStyle = '#94a3b8';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(textVal.toString(), xt, yt);
    }

    // Draw Needle for Current Pressure
    const currentP = Math.min(maxVal, Math.max(0, this.options.currentPressurePsig));
    const needleFrac = currentP / maxVal;
    const needleAngle = startAngle + (needleFrac * totalAngle);

    const nx = centerX + Math.cos(needleAngle) * (radius - 25);
    const ny = centerY + Math.sin(needleAngle) * (radius - 25);

    ctx.beginPath();
    ctx.moveTo(centerX, centerY);
    ctx.lineTo(nx, ny);
    ctx.strokeStyle = '#f43f5e';
    ctx.lineWidth = 3;
    ctx.stroke();

    // Center Hub Cap
    ctx.beginPath();
    ctx.arc(centerX, centerY, 9, 0, 2 * Math.PI);
    ctx.fillStyle = '#38bdf8';
    ctx.fill();
    ctx.strokeStyle = '#ffffff';
    ctx.lineWidth = 2;
    ctx.stroke();

    // Digital readout badge
    ctx.fillStyle = 'rgba(15, 23, 42, 0.9)';
    ctx.strokeStyle = '#38bdf8';
    ctx.lineWidth = 1;
    ctx.fillRect(centerX - 55, centerY + 45, 110, 32);
    ctx.strokeRect(centerX - 55, centerY + 45, 110, 32);

    ctx.font = 'bold 13px monospace';
    ctx.fillStyle = '#38bdf8';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(`${currentP} PSIG`, centerX, centerY + 61);
  }

  setPressure(psig) {
    this.options.currentPressurePsig = psig;
    this.render();
  }
}

if (typeof window !== 'undefined') {
  window.RefrigerantLeakDetectorWorkbench = RefrigerantLeakDetectorWorkbench;
}
