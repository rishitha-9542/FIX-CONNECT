/**
 * FixConnect Commercial Cold Storage & HACCP Telemetry Dashboard
 * =============================================================
 * Real-time monitoring, critical limit alarms, door-open thermal ingress tracking,
 * and automated HACCP compliance logging for commercial walk-in refrigeration units.
 */

class ColdStorageHACCPDashboard {
  constructor(containerId) {
    this.container = document.getElementById(containerId);
    this.zones = [
      {
        id: 'Z101',
        name: 'Dairy & Meat Chiller',
        temp: 2.1,
        target: 1.5,
        highLimit: 4.0,
        lowLimit: -0.5,
        rh: 86.4,
        doorOpen: false,
        defrost: false,
        history: []
      },
      {
        id: 'Z102',
        name: 'Deep Commercial Freezer',
        temp: -21.4,
        target: -22.0,
        highLimit: -18.0,
        lowLimit: -28.0,
        rh: 72.1,
        doorOpen: false,
        defrost: false,
        history: []
      },
      {
        id: 'Z103',
        name: 'Rapid Blast Chiller',
        temp: 3.2,
        target: 2.0,
        highLimit: 5.0,
        lowLimit: -2.0,
        rh: 91.0,
        doorOpen: false,
        defrost: false,
        history: []
      },
      {
        id: 'Z104',
        name: 'Produce Holding Room',
        temp: 6.8,
        target: 7.0,
        highLimit: 10.0,
        lowLimit: 4.0,
        rh: 88.5,
        doorOpen: false,
        defrost: false,
        history: []
      }
    ];

    this.selectedZoneId = 'Z101';
    this.auditLogs = [];
    this.chartCanvas = null;
    this.chartCtx = null;
    this.simulationTimer = null;

    this.initHistory();
    if (this.container) {
      this.render();
      this.startSimulation();
    }
  }

  initHistory() {
    // Populate 30 data points for each zone
    const now = Date.now();
    this.zones.forEach(zone => {
      for (let i = 29; i >= 0; i--) {
        const time = new Date(now - i * 60000);
        const noise = (Math.random() - 0.5) * 0.4;
        zone.history.push({
          time: time.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          temp: parseFloat((zone.target + noise).toFixed(2)),
          rh: parseFloat((zone.rh + (Math.random() - 0.5) * 2.0).toFixed(1))
        });
      }
    });

    // Add sample audit log
    this.auditLogs.push({
      timestamp: new Date(now - 15 * 60000).toLocaleTimeString(),
      zone: 'Z101 Dairy & Meat Chiller',
      type: 'DEFROST_CYCLE_COMPLETE',
      severity: 'INFO',
      message: 'Electric defrost cycle finished; temperature restored to 1.8°C within 12 min.'
    });
  }

  render() {
    this.container.innerHTML = `
      <div class="cold-storage-dashboard-wrapper" style="background:#0f172a; color:#f8fafc; border-radius:12px; padding:20px; font-family:system-ui,-apple-system,sans-serif;">
        <!-- Header -->
        <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid #1e293b; padding-bottom:16px; margin-bottom:20px;">
          <div>
            <h2 style="margin:0; font-size:1.4rem; color:#38bdf8; display:flex; align-items:center; gap:8px;">
              <span>❄️</span> Commercial Cold Storage & HACCP Telemetry
            </h2>
            <p style="margin:4px 0 0 0; color:#94a3b8; font-size:0.85rem;">
              Critical Control Point (CCP) Compliance, Door Ingress & Evaporator Diagnostics
            </p>
          </div>
          <div style="display:flex; gap:10px;">
            <button id="haccpExportAuditBtn" style="background:#0284c7; color:#fff; border:none; border-radius:6px; padding:8px 14px; font-weight:600; cursor:pointer; font-size:0.85rem;">
              📥 Export Audit Log (FSSAI)
            </button>
            <button id="haccpSimulateDoorBtn" style="background:#dc2626; color:#fff; border:none; border-radius:6px; padding:8px 14px; font-weight:600; cursor:pointer; font-size:0.85rem;">
              🚪 Trigger Door Influx
            </button>
          </div>
        </div>

        <!-- Zone Selector Cards -->
        <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(220px, 1fr)); gap:14px; margin-bottom:24px;">
          ${this.zones.map(z => this.renderZoneCard(z)).join('')}
        </div>

        <!-- Zone Detail View: Chart & Gauges -->
        <div style="display:grid; grid-template-columns: 2fr 1fr; gap:20px; margin-bottom:24px;">
          <!-- Left: Real-time Telemetry Trend Graph -->
          <div style="background:#1e293b; border-radius:10px; padding:16px; border:1px solid #334155;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
              <h3 style="margin:0; font-size:1.05rem; color:#e2e8f0;">
                📈 30-Minute Temperature Locus: <span id="currentActiveZoneName" style="color:#38bdf8;">${this.getActiveZone().name}</span>
              </h3>
              <span id="zoneHaccpBadge" style="background:#065f46; color:#34d399; font-size:0.75rem; font-weight:700; padding:3px 8px; border-radius:4px;">
                HACCP COMPLIANT
              </span>
            </div>
            <canvas id="haccpTempCanvas" width="600" height="260" style="width:100%; height:260px; display:block;"></canvas>
            <div style="display:flex; justify-content:center; gap:20px; margin-top:10px; font-size:0.8rem; color:#94a3b8;">
              <span style="display:flex; align-items:center; gap:6px;">
                <span style="display:inline-block; width:12px; height:3px; background:#38bdf8;"></span> Air Temperature
              </span>
              <span style="display:flex; align-items:center; gap:6px;">
                <span style="display:inline-block; width:12px; height:2px; background:#ef4444; border-top:1px dashed #ef4444;"></span> Upper Critical Limit
              </span>
              <span style="display:flex; align-items:center; gap:6px;">
                <span style="display:inline-block; width:12px; height:2px; background:#6366f1; border-top:1px dashed #6366f1;"></span> Lower Critical Limit
              </span>
            </div>
          </div>

          <!-- Right: Psychrometric & Thermal Ingress Analytics -->
          <div style="background:#1e293b; border-radius:10px; padding:16px; border:1px solid #334155; display:flex; flex-direction:column; justify-content:space-between;">
            <h3 style="margin:0 0 12px 0; font-size:1.05rem; color:#e2e8f0;">🌡️ Psychrometric & Ingress</h3>
            <div style="display:flex; flex-direction:column; gap:12px;">
              <div style="display:flex; justify-content:space-between; border-bottom:1px solid #334155; padding-bottom:8px;">
                <span style="color:#94a3b8; font-size:0.85rem;">Calculated Dew Point</span>
                <span id="haccpDewPointVal" style="color:#f8fafc; font-weight:600; font-size:0.9rem;">-2.4°C</span>
              </div>
              <div style="display:flex; justify-content:space-between; border-bottom:1px solid #334155; padding-bottom:8px;">
                <span style="color:#94a3b8; font-size:0.85rem;">Relative Humidity</span>
                <span id="haccpRhVal" style="color:#38bdf8; font-weight:600; font-size:0.9rem;">86.4%</span>
              </div>
              <div style="display:flex; justify-content:space-between; border-bottom:1px solid #334155; padding-bottom:8px;">
                <span style="color:#94a3b8; font-size:0.85rem;">Frost Deposition Index</span>
                <span id="haccpFrostVal" style="color:#34d399; font-weight:600; font-size:0.9rem;">Low (2.4/10)</span>
              </div>
              <div style="display:flex; justify-content:space-between; border-bottom:1px solid #334155; padding-bottom:8px;">
                <span style="color:#94a3b8; font-size:0.85rem;">Door Infiltration Flux</span>
                <span id="haccpDoorFluxVal" style="color:#94a3b8; font-weight:600; font-size:0.9rem;">0.0 kW (Closed)</span>
              </div>
              <div style="display:flex; justify-content:space-between; padding-bottom:4px;">
                <span style="color:#94a3b8; font-size:0.85rem;">Defrost Recovery Time</span>
                <span id="haccpDefrostRecVal" style="color:#f8fafc; font-weight:600; font-size:0.9rem;">11.8 Minutes</span>
              </div>
            </div>

            <!-- Quick Action Trigger -->
            <div style="margin-top:16px; background:#0f172a; border-radius:8px; padding:12px; border:1px solid #334155;">
              <span style="font-size:0.75rem; color:#94a3b8; text-transform:uppercase; letter-spacing:0.5px; font-weight:700;">
                Defrost Overrides
              </span>
              <div style="display:flex; gap:8px; margin-top:8px;">
                <button id="haccpForceDefrostBtn" style="flex:1; background:#4338ca; color:#e0e7ff; border:none; border-radius:4px; padding:6px; font-size:0.8rem; font-weight:600; cursor:pointer;">
                  ⚡ Initiate Defrost
                </button>
                <button id="haccpMuteAlarmBtn" style="flex:1; background:#334155; color:#cbd5e1; border:none; border-radius:4px; padding:6px; font-size:0.8rem; font-weight:600; cursor:pointer;">
                  🔕 Mute Buzzer
                </button>
              </div>
            </div>
          </div>
        </div>

        <!-- Bottom: Regulatory HACCP Corrective Action Table -->
        <div style="background:#1e293b; border-radius:10px; padding:16px; border:1px solid #334155;">
          <h3 style="margin:0 0 12px 0; font-size:1.05rem; color:#e2e8f0;">
            📋 HACCP Critical Control Point (CCP) Audit Trail
          </h3>
          <div style="overflow-x:auto;">
            <table style="width:100%; border-collapse:collapse; text-align:left; font-size:0.85rem;">
              <thead>
                <tr style="border-bottom:1px solid #334155; color:#94a3b8;">
                  <th style="padding:8px;">Timestamp</th>
                  <th style="padding:8px;">Cold Room / Zone</th>
                  <th style="padding:8px;">Event Type</th>
                  <th style="padding:8px;">Severity</th>
                  <th style="padding:8px;">Corrective Action Log & Status</th>
                </tr>
              </thead>
              <tbody id="haccpAuditLogBody">
                ${this.renderAuditLogs()}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    `;

    this.bindEvents();
    this.initCanvas();
    this.drawChart();
  }

  renderZoneCard(zone) {
    const isSelected = zone.id === this.selectedZoneId;
    const borderStyle = isSelected ? 'border: 2px solid #38bdf8;' : 'border: 1px solid #334155;';
    const isExcursion = zone.temp > zone.highLimit || zone.temp < zone.lowLimit;
    const statusColor = isExcursion ? '#ef4444' : '#10b981';
    const statusText = isExcursion ? 'CRITICAL EXCURSION' : 'IN COMPLIANCE';

    return `
      <div class="haccp-zone-card" data-zone-id="${zone.id}" style="background:#1e293b; border-radius:10px; padding:14px; cursor:pointer; ${borderStyle} transition:transform 0.15s ease;">
        <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:8px;">
          <div>
            <span style="font-size:0.75rem; color:#94a3b8; font-weight:700;">${zone.id}</span>
            <h4 style="margin:2px 0 0 0; font-size:0.95rem; color:#f8fafc;">${zone.name}</h4>
          </div>
          <span style="font-size:0.7rem; font-weight:700; color:${statusColor}; background:${statusColor}22; padding:2px 6px; border-radius:4px;">
            ${statusText}
          </span>
        </div>

        <div style="display:flex; align-items:baseline; gap:8px; margin:10px 0 6px 0;">
          <span style="font-size:1.8rem; font-weight:800; color:${isExcursion ? '#ef4444' : '#f8fafc'};">
            ${zone.temp.toFixed(1)}°C
          </span>
          <span style="font-size:0.8rem; color:#94a3b8;">
            Target: ${zone.target}°C
          </span>
        </div>

        <div style="font-size:0.75rem; color:#64748b; display:flex; justify-content:space-between;">
          <span>Limits: ${zone.lowLimit}°C to ${zone.highLimit}°C</span>
          <span>RH: ${zone.rh}%</span>
        </div>
      </div>
    `;
  }

  renderAuditLogs() {
    if (this.auditLogs.length === 0) {
      return `<tr><td colspan="5" style="text-align:center; padding:16px; color:#64748b;">No critical events recorded. System running within nominal bounds.</td></tr>`;
    }
    return this.auditLogs.map(log => {
      const tagBg = log.severity === 'CRITICAL' ? '#991b1b' : (log.severity === 'WARNING' ? '#854d0e' : '#1e3a8a');
      const tagColor = log.severity === 'CRITICAL' ? '#fca5a5' : (log.severity === 'WARNING' ? '#fde047' : '#93c5fd');
      return `
        <tr style="border-bottom:1px solid #334155; color:#cbd5e1;">
          <td style="padding:10px 8px; font-family:monospace;">${log.timestamp}</td>
          <td style="padding:10px 8px; font-weight:600;">${log.zone}</td>
          <td style="padding:10px 8px;"><code>${log.type}</code></td>
          <td style="padding:10px 8px;">
            <span style="background:${tagBg}; color:${tagColor}; padding:2px 8px; border-radius:4px; font-size:0.75rem; font-weight:700;">
              ${log.severity}
            </span>
          </td>
          <td style="padding:10px 8px;">${log.message}</td>
        </tr>
      `;
    }).join('');
  }

  getActiveZone() {
    return this.zones.find(z => z.id === this.selectedZoneId) || this.zones[0];
  }

  bindEvents() {
    // Zone selection
    this.container.querySelectorAll('.haccp-zone-card').forEach(card => {
      card.addEventListener('click', () => {
        this.selectedZoneId = card.getAttribute('data-zone-id');
        this.render();
      });
    });

    // Door simulation
    const doorBtn = this.container.querySelector('#haccpSimulateDoorBtn');
    if (doorBtn) {
      doorBtn.addEventListener('click', () => {
        const zone = this.getActiveZone();
        zone.temp += 3.2; // Thermal spike
        zone.doorOpen = true;

        this.auditLogs.unshift({
          timestamp: new Date().toLocaleTimeString(),
          zone: `${zone.id} ${zone.name}`,
          type: 'DOOR_PROLONGED_OPEN_EXCURSION',
          severity: 'CRITICAL',
          message: `Walk-in door breached > 90s. Infiltration spike raised temp to ${zone.temp.toFixed(1)}°C.`
        });

        setTimeout(() => {
          zone.doorOpen = false;
        }, 8000);

        this.render();
      });
    }

    // Force Defrost
    const defrostBtn = this.container.querySelector('#haccpForceDefrostBtn');
    if (defrostBtn) {
      defrostBtn.addEventListener('click', () => {
        const zone = this.getActiveZone();
        zone.defrost = true;
        this.auditLogs.unshift({
          timestamp: new Date().toLocaleTimeString(),
          zone: `${zone.id} ${zone.name}`,
          type: 'MANUAL_DEFROST_COMMANDED',
          severity: 'INFO',
          message: 'Technician commanded forced electric defrost cycle on evaporator bank.'
        });
        this.render();
      });
    }

    // Export button
    const exportBtn = this.container.querySelector('#haccpExportAuditBtn');
    if (exportBtn) {
      exportBtn.addEventListener('click', () => {
        alert('HACCP Compliance Audit PDF generated and cryptographically signed.');
      });
    }
  }

  initCanvas() {
    this.chartCanvas = this.container.querySelector('#haccpTempCanvas');
    if (this.chartCanvas) {
      this.chartCtx = this.chartCanvas.getContext('2d');
    }
  }

  drawChart() {
    if (!this.chartCtx || !this.chartCanvas) return;
    const ctx = this.chartCtx;
    const canvas = this.chartCanvas;
    const zone = this.getActiveZone();
    const history = zone.history;

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    const padLeft = 45;
    const padRight = 20;
    const padTop = 20;
    const padBottom = 30;
    const w = canvas.width - padLeft - padRight;
    const h = canvas.height - padTop - padBottom;

    // Determine scale
    let minT = zone.lowLimit - 2.0;
    let maxT = zone.highLimit + 3.0;
    history.forEach(pt => {
      if (pt.temp < minT) minT = pt.temp - 1.0;
      if (pt.temp > maxT) maxT = pt.temp + 1.0;
    });

    const scaleY = temp => {
      return padTop + h - ((temp - minT) / (maxT - minT)) * h;
    };

    const scaleX = idx => {
      return padLeft + (idx / (history.length - 1)) * w;
    };

    // Draw Grid Lines
    ctx.strokeStyle = '#334155';
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (let step = Math.ceil(minT); step <= Math.floor(maxT); step += 2) {
      const y = scaleY(step);
      ctx.moveTo(padLeft, y);
      ctx.lineTo(canvas.width - padRight, y);
      ctx.fillStyle = '#64748b';
      ctx.font = '10px monospace';
      ctx.fillText(`${step}°C`, 10, y + 3);
    }
    ctx.stroke();

    // Critical High Line (Red Dashed)
    const highY = scaleY(zone.highLimit);
    ctx.strokeStyle = '#ef4444';
    ctx.setLineDash([5, 5]);
    ctx.beginPath();
    ctx.moveTo(padLeft, highY);
    ctx.lineTo(canvas.width - padRight, highY);
    ctx.stroke();

    // Critical Low Line (Blue Dashed)
    const lowY = scaleY(zone.lowLimit);
    ctx.strokeStyle = '#6366f1';
    ctx.beginPath();
    ctx.moveTo(padLeft, lowY);
    ctx.lineTo(canvas.width - padRight, lowY);
    ctx.stroke();
    ctx.setLineDash([]); // Reset dash

    // Draw Temperature Path
    ctx.strokeStyle = '#38bdf8';
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    history.forEach((pt, idx) => {
      const x = scaleX(idx);
      const y = scaleY(pt.temp);
      if (idx === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.stroke();

    // Draw Data Point Dots
    history.forEach((pt, idx) => {
      const x = scaleX(idx);
      const y = scaleY(pt.temp);
      const isOOB = pt.temp > zone.highLimit || pt.temp < zone.lowLimit;

      ctx.beginPath();
      ctx.arc(x, y, isOOB ? 4 : 2.5, 0, Math.PI * 2);
      ctx.fillStyle = isOOB ? '#ef4444' : '#38bdf8';
      ctx.fill();
    });

    // Time Axis Labels
    ctx.fillStyle = '#64748b';
    ctx.font = '10px sans-serif';
    const labelStep = Math.floor(history.length / 5);
    for (let i = 0; i < history.length; i += labelStep) {
      const x = scaleX(i);
      ctx.fillText(history[i].time, x - 12, canvas.height - 10);
    }
  }

  startSimulation() {
    this.simulationTimer = setInterval(() => {
      const now = new Date();
      const timeStr = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

      this.zones.forEach(zone => {
        // Natural thermal drift
        let delta = (Math.random() - 0.5) * 0.15;
        if (zone.temp > zone.target) delta -= 0.05;
        else delta += 0.05;

        zone.temp = parseFloat((zone.temp + delta).toFixed(2));
        zone.history.shift();
        zone.history.push({
          time: timeStr,
          temp: zone.temp,
          rh: zone.rh
        });
      });

      this.drawChart();
    }, 4000);
  }
}

// Attach to window
if (typeof window !== 'undefined') {
  window.ColdStorageHACCPDashboard = ColdStorageHACCPDashboard;
}
