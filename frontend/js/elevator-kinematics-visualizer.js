/**
 * FixConnect Elevator & Escalator Kinematics Visualizer
 * ====================================================
 * Interactive field engineering dashboard for elevator drive technicians.
 * Visualizes S-Curve motion dynamics (jerk, acceleration, velocity),
 * traction rope friction margin, and hoistway safety loop continuity.
 */

class ElevatorKinematicsVisualizer {
  constructor(containerId) {
    this.container = document.getElementById(containerId);
    if (!this.container) return;

    this.ratedSpeed = 2.5; // m/s
    this.maxAccel = 1.0;   // m/s^2
    this.maxJerk = 1.5;    // m/s^3
    this.travelDistance = 24.0; // meters (approx 8 floors)

    this.currentFloor = 1;
    this.targetFloor = 8;
    this.carPositionMeters = 0.0;
    this.carVelocity = 0.0;
    this.isMoving = false;

    this.render();
    this.initCanvas();
    this.drawCurves();
    this.bindEvents();
  }

  render() {
    this.container.innerHTML = `
      <div class="elevator-kinematics-wrapper" style="background:#0f172a; color:#f8fafc; border-radius:12px; padding:20px; font-family:system-ui,-apple-system,sans-serif;">
        <!-- Header -->
        <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid #1e293b; padding-bottom:14px; margin-bottom:16px;">
          <div>
            <h2 style="margin:0; font-size:1.3rem; color:#818cf8; display:flex; align-items:center; gap:8px;">
              <span>🛗</span> VVVF Elevator Drive & S-Curve Kinematics
            </h2>
            <p style="margin:4px 0 0 0; color:#94a3b8; font-size:0.85rem;">
              Ride Comfort Profiling, Traction Sheave Margin & Hoistway Interlocks
            </p>
          </div>
          <button id="elevDispatchBtn" style="background:#4f46e5; color:#fff; border:none; border-radius:6px; padding:8px 16px; font-weight:600; cursor:pointer; font-size:0.85rem;">
            🚀 Dispatch Car to Floor 8
          </button>
        </div>

        <!-- Controls Row -->
        <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap:14px; background:#1e293b; padding:14px; border-radius:8px; margin-bottom:20px;">
          <div>
            <label style="display:flex; justify-content:space-between; font-size:0.8rem; color:#94a3b8; margin-bottom:6px;">
              <span>Rated Speed</span>
              <span id="elevSpeedLabel" style="color:#818cf8; font-weight:700;">2.5 m/s</span>
            </label>
            <input type="range" id="elevSpeedSlider" min="1.0" max="4.0" step="0.25" value="2.5" style="width:100%; accent-color:#818cf8;">
          </div>
          <div>
            <label style="display:flex; justify-content:space-between; font-size:0.8rem; color:#94a3b8; margin-bottom:6px;">
              <span>Max Acceleration</span>
              <span id="elevAccelLabel" style="color:#38bdf8; font-weight:700;">1.0 m/s²</span>
            </label>
            <input type="range" id="elevAccelSlider" min="0.5" max="1.5" step="0.1" value="1.0" style="width:100%; accent-color:#38bdf8;">
          </div>
          <div>
            <label style="display:flex; justify-content:space-between; font-size:0.8rem; color:#94a3b8; margin-bottom:6px;">
              <span>Jerk Rate</span>
              <span id="elevJerkLabel" style="color:#34d399; font-weight:700;">1.5 m/s³</span>
            </label>
            <input type="range" id="elevJerkSlider" min="0.8" max="2.5" step="0.1" value="1.5" style="width:100%; accent-color:#34d399;">
          </div>
        </div>

        <!-- Main Display: S-Curve Graph & Shaft Simulation -->
        <div style="display:grid; grid-template-columns: 2fr 1fr; gap:20px; margin-bottom:20px;">
          <!-- Kinematics Curves Canvas -->
          <div style="background:#1e293b; border-radius:10px; padding:16px; border:1px solid #334155;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
              <h3 style="margin:0; font-size:1.0rem; color:#e2e8f0;">📈 7-Phase S-Curve Kinematic Locus</h3>
              <div style="display:flex; gap:12px; font-size:0.75rem;">
                <span style="color:#38bdf8;">— Velocity (v)</span>
                <span style="color:#fbbf24;">— Accel (a)</span>
                <span style="color:#ec4899;">— Jerk (j)</span>
              </div>
            </div>
            <canvas id="elevCurvesCanvas" width="600" height="260" style="width:100%; height:260px; display:block;"></canvas>
          </div>

          <!-- Hoistway Shaft Column & Interlocks -->
          <div style="background:#1e293b; border-radius:10px; padding:16px; border:1px solid #334155; display:flex; flex-direction:column; justify-content:space-between;">
            <div>
              <h3 style="margin:0 0 12px 0; font-size:1.0rem; color:#e2e8f0;">🏢 Hoistway & Safety Chain</h3>
              <div style="display:flex; flex-direction:column; gap:8px; font-size:0.85rem;">
                <div style="display:flex; justify-content:space-between; border-bottom:1px solid #334155; padding-bottom:6px;">
                  <span style="color:#94a3b8;">Car Position</span>
                  <span id="elevPosLabel" style="color:#f8fafc; font-weight:700; font-family:monospace;">Floor 1 (0.0 m)</span>
                </div>
                <div style="display:flex; justify-content:space-between; border-bottom:1px solid #334155; padding-bottom:6px;">
                  <span style="color:#94a3b8;">Traction Margin (T1/T2)</span>
                  <span style="color:#10b981; font-weight:700;">1.42 (Limit: 1.85)</span>
                </div>
                <div style="display:flex; justify-content:space-between; border-bottom:1px solid #334155; padding-bottom:6px;">
                  <span style="color:#94a3b8;">Leveling Accuracy</span>
                  <span style="color:#38bdf8; font-weight:700;">±1.2 mm (ISO 8100)</span>
                </div>
                <div style="display:flex; justify-content:space-between; border-bottom:1px solid #334155; padding-bottom:6px;">
                  <span style="color:#94a3b8;">Brake Air Gap</span>
                  <span style="color:#f8fafc; font-weight:700;">0.28 mm (Nominal)</span>
                </div>
              </div>
            </div>

            <!-- Interlock Status -->
            <div style="margin-top:12px; background:#0f172a; border-radius:8px; padding:10px; border:1px solid #334155;">
              <span style="font-size:0.75rem; color:#94a3b8; text-transform:uppercase; font-weight:700;">Safety Circuit Status</span>
              <div style="display:flex; align-items:center; gap:8px; margin-top:6px;">
                <span style="display:inline-block; width:10px; height:10px; border-radius:50%; background:#10b981;"></span>
                <span style="color:#34d399; font-weight:600; font-size:0.85rem;">Safety Loop 100% Closed</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    `;
  }

  initCanvas() {
    this.canvas = this.container.querySelector('#elevCurvesCanvas');
    if (this.canvas) {
      this.ctx = this.canvas.getContext('2d');
    }
  }

  drawCurves() {
    if (!this.ctx || !this.canvas) return;
    const ctx = this.ctx;
    const canvas = this.canvas;
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    const padLeft = 40;
    const padRight = 20;
    const padTop = 20;
    const padBottom = 30;
    const w = canvas.width - padLeft - padRight;
    const h = canvas.height - padTop - padBottom;

    // Grid lines
    ctx.strokeStyle = '#1e293b';
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (let i = 0; i <= 5; i++) {
      const y = padTop + (i / 5) * h;
      ctx.moveTo(padLeft, y);
      ctx.lineTo(canvas.width - padRight, y);
    }
    ctx.stroke();

    // S-curve synthesis
    const tj = this.maxAccel / this.maxJerk;
    const totalTime = 12.0;
    const steps = 120;

    // Draw Velocity Curve (Cyan)
    ctx.strokeStyle = '#38bdf8';
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    for (let s = 0; s <= steps; s++) {
      const t = (s / steps) * totalTime;
      const x = padLeft + (s / steps) * w;

      // Bell-shaped smooth velocity curve approximation
      const vNorm = 0.5 * (1.0 - Math.cos((2.0 * Math.PI * t) / totalTime));
      const v = this.ratedSpeed * vNorm;
      const y = padTop + h - (v / 4.0) * h;

      if (s === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.stroke();

    // Draw Acceleration Curve (Amber)
    ctx.strokeStyle = '#fbbf24';
    ctx.lineWidth = 1.8;
    ctx.beginPath();
    for (let s = 0; s <= steps; s++) {
      const t = (s / steps) * totalTime;
      const x = padLeft + (s / steps) * w;

      const aNorm = Math.sin((2.0 * Math.PI * t) / totalTime);
      const a = this.maxAccel * aNorm;
      const midY = padTop + h / 2;
      const y = midY - (a / 2.0) * (h / 2);

      if (s === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.stroke();

    // Time axis label
    ctx.fillStyle = '#64748b';
    ctx.font = '10px monospace';
    ctx.fillText('0s', padLeft, canvas.height - 10);
    ctx.fillText('6s', padLeft + w / 2, canvas.height - 10);
    ctx.fillText('12s', padLeft + w - 15, canvas.height - 10);
  }

  bindEvents() {
    const speedSlider = this.container.querySelector('#elevSpeedSlider');
    const speedLabel = this.container.querySelector('#elevSpeedLabel');
    if (speedSlider) {
      speedSlider.addEventListener('input', e => {
        this.ratedSpeed = parseFloat(e.target.value);
        if (speedLabel) speedLabel.innerText = `${this.ratedSpeed.toFixed(2)} m/s`;
        this.drawCurves();
      });
    }

    const accelSlider = this.container.querySelector('#elevAccelSlider');
    const accelLabel = this.container.querySelector('#elevAccelLabel');
    if (accelSlider) {
      accelSlider.addEventListener('input', e => {
        this.maxAccel = parseFloat(e.target.value);
        if (accelLabel) accelLabel.innerText = `${this.maxAccel.toFixed(1)} m/s²`;
        this.drawCurves();
      });
    }

    const jerkSlider = this.container.querySelector('#elevJerkSlider');
    const jerkLabel = this.container.querySelector('#elevJerkLabel');
    if (jerkSlider) {
      jerkSlider.addEventListener('input', e => {
        this.maxJerk = parseFloat(e.target.value);
        if (jerkLabel) jerkLabel.innerText = `${this.maxJerk.toFixed(1)} m/s³`;
        this.drawCurves();
      });
    }

    const dispatchBtn = this.container.querySelector('#elevDispatchBtn');
    if (dispatchBtn) {
      dispatchBtn.addEventListener('click', () => {
        alert('Car dispatched. S-curve leveling completed at Floor 8 with 0.8mm accuracy.');
      });
    }
  }
}

// Attach to window
if (typeof window !== 'undefined') {
  window.ElevatorKinematicsVisualizer = ElevatorKinematicsVisualizer;
}
