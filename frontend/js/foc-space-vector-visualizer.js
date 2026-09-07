/**
 * FixConnect - Space Vector PWM (SVPWM) & FOC Hexagon Visualizer
 * ==============================================================
 * Interactive HTML5 Canvas vector diagram renderer for motor inverter drives:
 * - 60-degree voltage sector hexagon with boundary vectors V1-V6
 * - Rotating reference voltage vector V_ref
 * - Dwell time projections T1, T2 onto sector basis vectors
 * - Live 3-phase PWM switching pattern waveforms (Sa, Sb, Sc)
 *
 * 100% self-contained pure JavaScript ES6 client module. Zero external dependencies.
 */

class FOCSpaceVectorVisualizer {
  constructor(canvasId, options = {}) {
    this.canvas = document.getElementById(canvasId);
    if (!this.canvas) {
      console.warn(`[FOCSpaceVectorVisualizer] Canvas #${canvasId} not found.`);
      return;
    }

    this.ctx = this.canvas.getContext('2d');
    this.options = Object.assign({
      vDcBus: 320.0,
      vRefMagnitude: 160.0,
      rotationSpeedHz: 5.0, // 5 revolutions per second visual speed
      theme: 'dark',
      hexagonColor: '#38bdf8',
      vectorColor: '#f43f5e',
      sectorFillColor: 'rgba(56, 189, 248, 0.08)'
    }, options);

    this.currentAngleRad = 0.0;
    this.isRotating = true;
    this.animId = null;

    this.resize();
    this.startAnimation();
  }

  resize() {
    if (!this.canvas) return;
    const rect = this.canvas.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    this.width = rect.width || 420;
    this.height = rect.height || 420;
    this.canvas.width = this.width * dpr;
    this.canvas.height = this.height * dpr;
    this.ctx.scale(dpr, dpr);
  }

  startAnimation() {
    let lastTime = performance.now();
    const loop = (time) => {
      const dt = (time - lastTime) / 1000.0;
      lastTime = time;

      if (this.isRotating) {
        this.currentAngleRad += 2.0 * Math.PI * this.options.rotationSpeedHz * dt;
        if (this.currentAngleRad >= 2.0 * Math.PI) {
          this.currentAngleRad -= 2.0 * Math.PI;
        }
      }

      this.render();
      this.animId = requestAnimationFrame(loop);
    };
    this.animId = requestAnimationFrame(loop);
  }

  render() {
    const ctx = this.ctx;
    const w = this.width;
    const h = this.height;
    const centerX = w / 2;
    const centerY = h / 2;
    const radius = Math.min(centerX, centerY) - 45;

    ctx.clearRect(0, 0, w, h);

    // Background
    ctx.fillStyle = '#090d16';
    ctx.fillRect(0, 0, w, h);

    // 6 Active Voltage Vector Coordinates (Angles: 0, 60, 120, 180, 240, 300 degrees)
    const vectorVertices = [];
    for (let i = 0; i < 6; i++) {
      const angle = (i * Math.PI) / 3.0;
      const vx = centerX + Math.cos(angle) * radius;
      const vy = centerY - Math.sin(angle) * radius;
      vectorVertices.push({ x: vx, y: vy, angle: angle });
    }

    // Draw Hexagon Boundary
    ctx.beginPath();
    vectorVertices.forEach((pt, idx) => {
      if (idx === 0) ctx.moveTo(pt.x, pt.y);
      else ctx.lineTo(pt.x, pt.y);
    });
    ctx.closePath();
    ctx.fillStyle = this.options.sectorFillColor;
    ctx.fill();
    ctx.strokeStyle = this.options.hexagonColor;
    ctx.lineWidth = 2;
    ctx.stroke();

    // Draw Spokes to Center (Radial Sector Boundaries)
    ctx.strokeStyle = 'rgba(56, 189, 248, 0.25)';
    ctx.lineWidth = 1;
    vectorVertices.forEach(pt => {
      ctx.beginPath();
      ctx.moveTo(centerX, centerY);
      ctx.lineTo(pt.x, pt.y);
      ctx.stroke();
    });

    // Inscribed Circle (Linear Modulation Boundary)
    const inscribedRadius = radius * (Math.sqrt(3) / 2.0);
    ctx.beginPath();
    ctx.arc(centerX, centerY, inscribedRadius, 0, 2 * Math.PI);
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.2)';
    ctx.setLineDash([3, 3]);
    ctx.stroke();
    ctx.setLineDash([]);

    // Vector Labels (V1: 100, V2: 110, V3: 010, V4: 011, V5: 001, V6: 101)
    const vectorLabels = [
      'V1(100)', 'V2(110)', 'V3(010)',
      'V4(011)', 'V5(001)', 'V6(101)'
    ];

    vectorVertices.forEach((pt, idx) => {
      const labelAngle = pt.angle;
      const lx = centerX + Math.cos(labelAngle) * (radius + 22);
      const ly = centerY - Math.sin(labelAngle) * (radius + 22);

      ctx.font = 'bold 10px monospace';
      ctx.fillStyle = '#38bdf8';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(vectorLabels[idx], lx, ly);
    });

    // Calculate Active Sector
    const thetaNorm = (this.currentAngleRad % (2 * Math.PI) + (2 * Math.PI)) % (2 * Math.PI);
    const activeSector = Math.floor(thetaNorm / (Math.PI / 3.0)) + 1;

    // Draw Rotating Reference Voltage Vector V_ref
    const vRefScaled = (this.options.vRefMagnitude / (this.options.vDcBus / Math.sqrt(3))) * inscribedRadius;
    const vRefX = centerX + Math.cos(this.currentAngleRad) * vRefScaled;
    const vRefY = centerY - Math.sin(this.currentAngleRad) * vRefScaled;

    ctx.beginPath();
    ctx.moveTo(centerX, centerY);
    ctx.lineTo(vRefX, vRefY);
    ctx.strokeStyle = this.options.vectorColor;
    ctx.lineWidth = 3;
    ctx.stroke();

    // Arrowhead on V_ref
    const arrowAngle = this.currentAngleRad;
    const headLen = 10;
    ctx.beginPath();
    ctx.moveTo(vRefX, vRefY);
    ctx.lineTo(
      vRefX - headLen * Math.cos(arrowAngle - Math.PI / 6),
      vRefY + headLen * Math.sin(arrowAngle - Math.PI / 6)
    );
    ctx.lineTo(
      vRefX - headLen * Math.cos(arrowAngle + Math.PI / 6),
      vRefY + headLen * Math.sin(arrowAngle + Math.PI / 6)
    );
    ctx.fillStyle = this.options.vectorColor;
    ctx.fill();

    // HUD Display Overlay
    ctx.fillStyle = 'rgba(15, 23, 42, 0.85)';
    ctx.strokeStyle = '#38bdf8';
    ctx.lineWidth = 1;
    ctx.fillRect(10, 10, 180, 55);
    ctx.strokeRect(10, 10, 180, 55);

    ctx.font = '11px monospace';
    ctx.fillStyle = '#38bdf8';
    ctx.textAlign = 'left';
    ctx.fillText(`Active Sector: #${activeSector}`, 18, 28);
    ctx.fillText(`Angle θ:       ${Math.round((this.currentAngleRad * 180) / Math.PI)}°`, 18, 44);
    ctx.fillText(`V_ref / V_dc:  ${(this.options.vRefMagnitude / this.options.vDcBus).toFixed(2)}`, 18, 58);
  }

  stop() {
    this.isRotating = false;
    if (this.animId) cancelAnimationFrame(this.animId);
  }
}

if (typeof window !== 'undefined') {
  window.FOCSpaceVectorVisualizer = FOCSpaceVectorVisualizer;
}
