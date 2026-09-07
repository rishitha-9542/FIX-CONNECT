/**
 * FixConnect - IoT Appliance Telemetry Oscilloscope & Preemptive Health Monitor
 * Real-time canvas waveform visualizer, electrical stress meters,
 * and automated preemptive booking dispatch integration.
 */

(function () {
    'use strict';

    class IoTTelemetryMonitorController {
        constructor() {
            this.canvas = null;
            this.ctx = null;
            this.animId = null;
            this.currentVoltage = 228.4;
            this.currentAmps = 6.4;
            this.powerFactor = 0.91;
            this.deltaTCelsius = 11.2;
            this.healthScore = 92;
            this.faultStreak = 0;
            this.isSimulating = true;
            this.init();
        }

        init() {
            this.initCanvas();
            this.bindControls();
            this.startOscilloscopeLoop();
            this.startMetricSimulation();
        }

        initCanvas() {
            this.canvas = document.getElementById('iotOscilloscopeCanvas');
            if (this.canvas) {
                this.ctx = this.canvas.getContext('2d');
            }
        }

        bindControls() {
            const btnInjectFault = document.getElementById('btnInjectCapacitorFault');
            if (btnInjectFault) {
                btnInjectFault.addEventListener('click', () => this.simulateCapacitorDegradation());
            }

            const btnResetNormal = document.getElementById('btnResetTelemetryNormal');
            if (btnResetNormal) {
                btnResetNormal.addEventListener('click', () => this.resetToNominal());
            }

            const btnPreemptiveBook = document.getElementById('btnDispatchPreemptiveTech');
            if (btnPreemptiveBook) {
                btnPreemptiveBook.addEventListener('click', () => {
                    window.location.href = '/customer/book-service.html?appliance=AIR_CONDITIONER&reason=PREEMPTIVE_IOT_ALERT';
                });
            }
        }

        startOscilloscopeLoop() {
            if (!this.canvas || !this.ctx) return;
            const width = this.canvas.width;
            const height = this.canvas.height;

            const render = () => {
                // Background
                this.ctx.fillStyle = '#090d16';
                this.ctx.fillRect(0, 0, width, height);

                // Grid lines
                this.ctx.strokeStyle = '#1e293b';
                this.ctx.lineWidth = 1;
                for (let x = 0; x < width; x += 40) {
                    this.ctx.beginPath();
                    this.ctx.moveTo(x, 0);
                    this.ctx.lineTo(x, height);
                    this.ctx.stroke();
                }
                for (let y = 0; y < height; y += 30) {
                    this.ctx.beginPath();
                    this.ctx.moveTo(0, y);
                    this.ctx.lineTo(width, y);
                    this.ctx.stroke();
                }

                // Voltage wave (Cyan)
                this.ctx.strokeStyle = '#06b6d4';
                this.ctx.lineWidth = 2;
                this.ctx.beginPath();
                const now = Date.now() * 0.005;
                for (let x = 0; x < width; x++) {
                    const y = height / 2 + Math.sin(x * 0.04 + now) * (this.currentVoltage / 230 * 45);
                    if (x === 0) this.ctx.moveTo(x, y);
                    else this.ctx.lineTo(x, y);
                }
                this.ctx.stroke();

                // Current wave (Amber/Phase shifted by Power Factor)
                const phaseShift = Math.acos(Math.max(0.1, Math.min(1.0, this.powerFactor)));
                this.ctx.strokeStyle = this.powerFactor < 0.75 ? '#ef4444' : '#f59e0b';
                this.ctx.lineWidth = 2;
                this.ctx.beginPath();
                for (let x = 0; x < width; x++) {
                    const y = height / 2 + Math.sin(x * 0.04 + now - phaseShift) * (this.currentAmps * 5);
                    if (x === 0) this.ctx.moveTo(x, y);
                    else this.ctx.lineTo(x, y);
                }
                this.ctx.stroke();

                if (this.isSimulating) {
                    this.animId = requestAnimationFrame(render);
                }
            };

            this.animId = requestAnimationFrame(render);
        }

        startMetricSimulation() {
            setInterval(() => {
                if (!this.isSimulating) return;

                // Add minor realistic jitter
                const jitterV = (Math.random() - 0.5) * 1.5;
                const jitterA = (Math.random() - 0.5) * 0.1;
                this.currentVoltage = Math.round((this.currentVoltage + jitterV) * 10) / 10;
                this.currentAmps = Math.round((this.currentAmps + jitterA) * 10) / 10;

                this.updateMetricDisplays();
            }, 1500);
        }

        simulateCapacitorDegradation() {
            this.powerFactor = 0.62;  // Severe phase lag
            this.currentAmps = 11.8;   // High inductive current spike
            this.healthScore = 48;
            this.faultStreak += 1;
            this.updateMetricDisplays();
            this.showPreemptiveAlert();
        }

        resetToNominal() {
            this.powerFactor = 0.92;
            this.currentAmps = 6.4;
            this.currentVoltage = 228.4;
            this.healthScore = 94;
            this.faultStreak = 0;
            this.updateMetricDisplays();
            this.hidePreemptiveAlert();
        }

        updateMetricDisplays() {
            const elV = document.getElementById('iotVoltageVal');
            const elA = document.getElementById('iotCurrentVal');
            const elPf = document.getElementById('iotPfVal');
            const elScore = document.getElementById('iotHealthScoreVal');
            const elHealthRing = document.getElementById('iotHealthRing');

            if (elV) elV.textContent = `${this.currentVoltage.toFixed(1)} V`;
            if (elA) elA.textContent = `${this.currentAmps.toFixed(1)} A`;
            if (elPf) {
                elPf.textContent = `${this.powerFactor.toFixed(2)}`;
                elPf.style.color = this.powerFactor < 0.75 ? '#ef4444' : '#10b981';
            }
            if (elScore) {
                elScore.textContent = `${this.healthScore}%`;
                elScore.style.color = this.healthScore >= 80 ? '#10b981' : (this.healthScore >= 50 ? '#f59e0b' : '#ef4444');
            }
        }

        showPreemptiveAlert() {
            const banner = document.getElementById('iotAnomalyBanner');
            if (banner) {
                banner.style.display = 'block';
                banner.className = 'alert alert-danger';
                banner.innerHTML = `
                    <strong>⚠️ Critical Capacitor Degradation Detected!</strong>
                    <div>Power factor has collapsed to ${this.powerFactor.toFixed(2)} (Normal &gt; 0.85). Compressor motor at imminent risk of burnout.</div>
                    <div style="margin-top:8px;">
                        <button id="btnDispatchPreemptiveTech" class="btn btn-sm btn-danger">⚡ Dispatch Technician Immediately</button>
                    </div>
                `;
                const btn = document.getElementById('btnDispatchPreemptiveTech');
                if (btn) {
                    btn.addEventListener('click', () => {
                        window.location.href = '/customer/book-service.html?appliance=AIR_CONDITIONER&reason=PREEMPTIVE_CAPACITOR_ALERT';
                    });
                }
            }
        }

        hidePreemptiveAlert() {
            const banner = document.getElementById('iotAnomalyBanner');
            if (banner) {
                banner.style.display = 'none';
            }
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => {
            window.fixConnectIoT = new IoTTelemetryMonitorController();
        });
    } else {
        window.fixConnectIoT = new IoTTelemetryMonitorController();
    }
})();
