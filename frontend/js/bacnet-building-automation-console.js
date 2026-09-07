/**
 * FixConnect BACnet Building Automation & AHU Controls Console
 * ============================================================
 * Interactive field diagnostic tool for BMS technicians.
 * Visualizes 16-level BACnet priority array arbitration, COV subscriptions,
 * and live actuator override manipulation.
 */

class BACnetBuildingAutomationConsole {
  constructor(containerId) {
    this.container = document.getElementById(containerId);
    if (!this.container) return;

    this.points = [
      { id: 'AI_1', name: 'AHU Supply Air Temp', type: 'AI', value: 14.2, unit: '°C', commandable: false },
      { id: 'AI_2', name: 'AHU Return Air Temp', type: 'AI', value: 23.8, unit: '°C', commandable: false },
      { id: 'AI_3', name: 'AHU Duct Static Pressure', type: 'AI', value: 320, unit: 'Pa', commandable: false },
      { id: 'AO_1', name: 'Chilled Water Valve Actuator', type: 'AO', value: 45.0, unit: '%', commandable: true, activePriority: 16 },
      { id: 'AO_2', name: 'Supply Fan VFD Speed', type: 'AO', value: 68.0, unit: '%', commandable: true, activePriority: 16 },
      { id: 'AO_3', name: 'Outdoor Air Damper Position', type: 'AO', value: 20.0, unit: '%', commandable: true, activePriority: 16 }
    ];

    this.selectedPointId = 'AO_1';
    this.prioritySlots = new Array(17).fill(null);
    this.prioritySlots[16] = 45.0; // Base schedule default

    this.render();
    this.bindEvents();
    this.startLiveTelemetry();
  }

  render() {
    const selectedPoint = this.points.find(p => p.id === this.selectedPointId) || this.points[3];

    this.container.innerHTML = `
      <div class="bacnet-console-wrapper" style="background:#0f172a; color:#f8fafc; border-radius:12px; padding:20px; font-family:system-ui,-apple-system,sans-serif;">
        <!-- Header -->
        <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid #1e293b; padding-bottom:14px; margin-bottom:16px;">
          <div>
            <h2 style="margin:0; font-size:1.3rem; color:#38bdf8; display:flex; align-items:center; gap:8px;">
              <span>🏢</span> BACnet/IP Field Gateway & Priority Array Console
            </h2>
            <p style="margin:4px 0 0 0; color:#94a3b8; font-size:0.85rem;">
              ANSI/ASHRAE 135 Compliant 16-Level Priority Arbitration & Actuator Command Overrides
            </p>
          </div>
          <span style="background:#065f46; color:#34d399; font-size:0.75rem; font-weight:700; padding:4px 10px; border-radius:4px;">
            BACNET ONLINE: DEVICE 12001
          </span>
        </div>

        <!-- Layout: Point Table & 16-Level Priority Array -->
        <div style="display:grid; grid-template-columns: 1.2fr 1fr; gap:20px;">
          <!-- Left: BACnet Points Table -->
          <div style="background:#1e293b; border-radius:10px; padding:16px; border:1px solid #334155;">
            <h3 style="margin:0 0 12px 0; font-size:1.0rem; color:#e2e8f0;">📡 Active BACnet Objects</h3>
            <div style="overflow-x:auto;">
              <table style="width:100%; border-collapse:collapse; font-size:0.85rem; text-align:left;">
                <thead>
                  <tr style="border-bottom:1px solid #334155; color:#94a3b8;">
                    <th style="padding:8px;">Point ID</th>
                    <th style="padding:8px;">Object Name</th>
                    <th style="padding:8px;">Present Value</th>
                    <th style="padding:8px;">Status</th>
                  </tr>
                </thead>
                <tbody>
                  ${this.points.map(p => this.renderPointRow(p)).join('')}
                </tbody>
              </table>
            </div>
          </div>

          <!-- Right: 16-Level Priority Array Inspector -->
          <div style="background:#1e293b; border-radius:10px; padding:16px; border:1px solid #334155; display:flex; flex-direction:column; justify-content:space-between;">
            <div>
              <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
                <h3 style="margin:0; font-size:1.0rem; color:#e2e8f0;">
                  🎛️ Priority Array: <span style="color:#38bdf8;">${selectedPoint.name}</span>
                </h3>
              </div>

              <!-- Quick Override Form -->
              <div style="background:#0f172a; padding:12px; border-radius:8px; border:1px solid #334155; margin-bottom:14px;">
                <div style="display:flex; gap:10px; align-items:center;">
                  <select id="bacnetOverrideLevel" style="background:#1e293b; color:#fff; border:1px solid #334155; padding:6px 10px; border-radius:4px; font-size:0.8rem;">
                    <option value="1">Priority 1 (Life Safety / Fire)</option>
                    <option value="8" selected>Priority 8 (Manual Operator Override)</option>
                    <option value="10">Priority 10 (Energy Optimization)</option>
                    <option value="16">Priority 16 (Normal Schedule)</option>
                  </select>
                  <input type="number" id="bacnetOverrideVal" value="100.0" style="width:70px; background:#1e293b; color:#fff; border:1px solid #334155; padding:6px 8px; border-radius:4px; font-size:0.85rem;" />
                  <button id="bacnetWriteBtn" style="background:#0284c7; color:#fff; border:none; border-radius:4px; padding:6px 12px; font-size:0.8rem; font-weight:600; cursor:pointer;">
                    Write
                  </button>
                  <button id="bacnetRelinquishBtn" style="background:#475569; color:#fff; border:none; border-radius:4px; padding:6px 10px; font-size:0.8rem; font-weight:600; cursor:pointer;">
                    Relinquish
                  </button>
                </div>
              </div>

              <!-- Priority Slots Stack -->
              <div style="display:flex; flex-direction:column; gap:4px; max-height:220px; overflow-y:auto;">
                ${this.renderPrioritySlots()}
              </div>
            </div>

            <div style="margin-top:12px; font-size:0.75rem; color:#64748b;">
              Present Value resolves to highest active numerical priority slot.
            </div>
          </div>
        </div>
      </div>
    `;
  }

  renderPointRow(point) {
    const isSelected = point.id === this.selectedPointId;
    const rowBg = isSelected ? 'background:#334155;' : '';
    const badge = point.commandable ? '<span style="color:#38bdf8; font-size:0.7rem; background:#0284c722; padding:2px 6px; border-radius:4px;">CMD</span>' : '<span style="color:#94a3b8; font-size:0.7rem;">RO</span>';

    return `
      <tr class="bacnet-point-row" data-point-id="${point.id}" style="${rowBg} cursor:pointer; border-bottom:1px solid #334155;">
        <td style="padding:8px; font-family:monospace; color:#94a3b8;">${point.id}</td>
        <td style="padding:8px; font-weight:600;">${point.name}</td>
        <td style="padding:8px; font-family:monospace; font-weight:700; color:#f8fafc;">
          <span id="bacnetVal_${point.id}">${point.value.toFixed(1)}</span> ${point.unit}
        </td>
        <td style="padding:8px;">${badge}</td>
      </tr>
    `;
  }

  renderPrioritySlots() {
    const labels = {
      1: '1: Manual Life Safety',
      2: '2: Automatic Life Safety',
      8: '8: Manual Operator',
      10: '10: Energy Mgmt',
      16: '16: Normal Schedule'
    };

    let html = '';
    [1, 2, 8, 10, 16].forEach(lvl => {
      const val = this.prioritySlots[lvl];
      const hasVal = val !== null;
      const highlight = hasVal ? 'border-left: 3px solid #38bdf8; background:#0f172a;' : 'color:#64748b;';
      html += `
        <div style="display:flex; justify-content:space-between; padding:4px 8px; font-size:0.8rem; border-radius:4px; ${highlight}">
          <span>${labels[lvl]}</span>
          <span style="font-family:monospace; font-weight:700; color:${hasVal ? '#38bdf8' : '#64748b'};">
            ${hasVal ? `${val.toFixed(1)}%` : 'Null (Relinquished)'}
          </span>
        </div>
      `;
    });
    return html;
  }

  bindEvents() {
    this.container.querySelectorAll('.bacnet-point-row').forEach(row => {
      row.addEventListener('click', () => {
        this.selectedPointId = row.getAttribute('data-point-id');
        this.render();
      });
    });

    const writeBtn = this.container.querySelector('#bacnetWriteBtn');
    if (writeBtn) {
      writeBtn.addEventListener('click', () => {
        const lvl = parseInt(this.container.querySelector('#bacnetOverrideLevel').value);
        const val = parseFloat(this.container.querySelector('#bacnetOverrideVal').value);
        this.prioritySlots[lvl] = val;

        const p = this.points.find(x => x.id === this.selectedPointId);
        if (p) p.value = val;
        this.render();
      });
    }

    const relBtn = this.container.querySelector('#bacnetRelinquishBtn');
    if (relBtn) {
      relBtn.addEventListener('click', () => {
        const lvl = parseInt(this.container.querySelector('#bacnetOverrideLevel').value);
        this.prioritySlots[lvl] = null;

        let activeVal = 45.0; // fallback
        for (let i = 1; i <= 16; i++) {
          if (this.prioritySlots[i] !== null) {
            activeVal = this.prioritySlots[i];
            break;
          }
        }
        const p = this.points.find(x => x.id === this.selectedPointId);
        if (p) p.value = activeVal;
        this.render();
      });
    }
  }

  startLiveTelemetry() {
    setInterval(() => {
      // Simulate subtle analog fluctuations
      this.points.forEach(p => {
        if (!p.commandable) {
          const delta = (Math.random() - 0.5) * 0.2;
          p.value = parseFloat((p.value + delta).toFixed(1));
          const el = this.container.querySelector(`#bacnetVal_${p.id}`);
          if (el) el.innerText = p.value.toFixed(1);
        }
      });
    }, 2500);
  }
}

// Attach to window
if (typeof window !== 'undefined') {
  window.BACnetBuildingAutomationConsole = BACnetBuildingAutomationConsole;
}
