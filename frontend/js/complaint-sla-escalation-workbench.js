/**
 * FixConnect - Complaint SLA & Dispute Escalation Workbench
 * =========================================================
 * Enterprise support console for dispute arbitration, real-time SLA countdown
 * tracking, evidence binder inspection, and automated customer compensation.
 */

class ComplaintSLAEscalationWorkbench {
  constructor(containerId) {
    this.container = document.getElementById(containerId);
    if (!this.container) return;

    this.complaints = [
      {
        id: 'CMP-2026-081',
        customerName: 'Aarav Patel',
        customerPhone: '+91 98******12',
        loyaltyTier: 'PLATINUM',
        technicianName: 'Suresh Verma',
        bookingId: 'BK-2026-904',
        category: 'SAFETY_HAZARD_LEAK',
        severity: 'CRITICAL',
        targetHours: 1.3, // Accelerated Platinum SLA
        elapsedHours: 0.8,
        status: 'INVESTIGATING',
        description: 'Refrigerant R32 hissed loudly from indoor flare nut after installation. Strong gas odor in bedroom.',
        bookingCost: 2800
      },
      {
        id: 'CMP-2026-082',
        customerName: 'Priya Sharma',
        customerPhone: '+91 94******88',
        loyaltyTier: 'GOLD',
        technicianName: 'Ramesh Kumar',
        bookingId: 'BK-2026-912',
        category: 'FALSE_COMPLETION',
        severity: 'HIGH',
        targetHours: 3.2,
        elapsedHours: 4.1, // Breached
        status: 'ESCALATED',
        description: 'Technician marked microwave oven repair as completed while I was away. Appliance still completely dead.',
        bookingCost: 1450
      },
      {
        id: 'CMP-2026-083',
        customerName: 'Kiran Reddy',
        customerPhone: '+91 91******34',
        loyaltyTier: 'STANDARD',
        technicianName: 'Anil Rao',
        bookingId: 'BK-2026-890',
        category: 'OVERCHARGING',
        severity: 'MEDIUM',
        targetHours: 12.0,
        elapsedHours: 5.4,
        status: 'OPEN',
        description: 'Billed for PCB capacitor replacement (₹1200) without providing written estimate beforehand.',
        bookingCost: 2100
      },
      {
        id: 'CMP-2026-084',
        customerName: 'Neha Deshmukh',
        customerPhone: '+91 97******56',
        loyaltyTier: 'SILVER',
        technicianName: 'Vikram Singh',
        bookingId: 'BK-2026-921',
        category: 'UNPROFESSIONAL_BEHAVIOR',
        severity: 'LOW',
        targetHours: 21.6,
        elapsedHours: 3.2,
        status: 'OPEN',
        description: 'Technician arrived 45 minutes late and tracked muddy footprints into living room.',
        bookingCost: 800
      }
    ];

    this.selectedComplaintId = 'CMP-2026-081';
    this.filterSeverity = 'ALL';
    this.searchQuery = '';

    this.render();
    this.bindEvents();
    this.startCountdownLoop();
  }

  getFilteredComplaints() {
    return this.complaints.filter(c => {
      const matchSeverity = this.filterSeverity === 'ALL' || c.severity === this.filterSeverity;
      const q = this.searchQuery.toLowerCase();
      const matchSearch = !q ||
        c.id.toLowerCase().includes(q) ||
        c.customerName.toLowerCase().includes(q) ||
        c.category.toLowerCase().includes(q) ||
        c.technicianName.toLowerCase().includes(q);
      return matchSeverity && matchSearch;
    });
  }

  getActiveComplaint() {
    return this.complaints.find(c => c.id === this.selectedComplaintId) || this.complaints[0];
  }

  render() {
    const active = this.getActiveComplaint();
    const filtered = this.getFilteredComplaints();

    this.container.innerHTML = `
      <div class="sla-workbench-wrapper" style="background:#0f172a; color:#f8fafc; border-radius:12px; padding:20px; font-family:system-ui,-apple-system,sans-serif;">
        <!-- Header -->
        <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid #1e293b; padding-bottom:14px; margin-bottom:16px;">
          <div>
            <h2 style="margin:0; font-size:1.3rem; color:#ef4444; display:flex; align-items:center; gap:8px;">
              <span>🚨</span> Complaint SLA & Dispute Escalation Workbench
            </h2>
            <p style="margin:4px 0 0 0; color:#94a3b8; font-size:0.85rem;">
              Multi-Tier Escalation, Evidence Dossiers & Automated Compensation Vouchers
            </p>
          </div>
          <div style="display:flex; gap:10px;">
            <button id="slaSweepBtn" style="background:#dc2626; color:#fff; border:none; border-radius:6px; padding:8px 14px; font-weight:600; cursor:pointer; font-size:0.85rem;">
              ⚡ Run Escalation Sweep
            </button>
          </div>
        </div>

        <!-- Filter Controls -->
        <div style="display:flex; gap:12px; margin-bottom:18px; flex-wrap:wrap;">
          <input type="text" id="slaSearchInput" placeholder="Search by Complaint ID, customer, or category..." value="${this.searchQuery}" style="flex:1; min-width:200px; background:#1e293b; border:1px solid #334155; color:#fff; padding:8px 12px; border-radius:6px; font-size:0.85rem;" />
          <select id="slaSeverityFilter" style="background:#1e293b; border:1px solid #334155; color:#fff; padding:8px 12px; border-radius:6px; font-size:0.85rem;">
            <option value="ALL" ${this.filterSeverity === 'ALL' ? 'selected' : ''}>All Severities</option>
            <option value="CRITICAL" ${this.filterSeverity === 'CRITICAL' ? 'selected' : ''}>Critical (2h SLA)</option>
            <option value="HIGH" ${this.filterSeverity === 'HIGH' ? 'selected' : ''}>High (4h SLA)</option>
            <option value="MEDIUM" ${this.filterSeverity === 'MEDIUM' ? 'selected' : ''}>Medium (12h SLA)</option>
            <option value="LOW" ${this.filterSeverity === 'LOW' ? 'selected' : ''}>Low (24h SLA)</option>
          </select>
        </div>

        <!-- 2-Column Split View: List & Evidence Binder -->
        <div style="display:grid; grid-template-columns: 1.2fr 1fr; gap:20px;">
          <!-- Left: Complaint Cards List -->
          <div style="display:flex; flex-direction:column; gap:12px;">
            ${filtered.map(c => this.renderComplaintCard(c)).join('')}
          </div>

          <!-- Right: Dispute Detail & Compensation Box -->
          <div style="background:#1e293b; border-radius:10px; padding:18px; border:1px solid #334155; display:flex; flex-direction:column; justify-content:space-between;">
            <div>
              <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:12px;">
                <div>
                  <span style="font-size:0.75rem; color:#94a3b8; font-weight:700;">${active.id}</span>
                  <h3 style="margin:2px 0 0 0; font-size:1.1rem; color:#f8fafc;">${active.category.replace(/_/g, ' ')}</h3>
                </div>
                <span style="background:${this.getSeverityBadgeColor(active.severity)}; color:#fff; font-size:0.7rem; font-weight:800; padding:3px 8px; border-radius:4px;">
                  ${active.severity}
                </span>
              </div>

              <!-- Customer & Tech Info -->
              <div style="background:#0f172a; border-radius:8px; padding:12px; margin-bottom:14px; font-size:0.85rem; border:1px solid #334155;">
                <div style="display:flex; justify-content:space-between; margin-bottom:6px;">
                  <span style="color:#94a3b8;">Customer:</span>
                  <span style="font-weight:700; color:#f8fafc;">${active.customerName} (${active.loyaltyTier})</span>
                </div>
                <div style="display:flex; justify-content:space-between; margin-bottom:6px;">
                  <span style="color:#94a3b8;">Technician:</span>
                  <span style="font-weight:600; color:#38bdf8;">${active.technicianName}</span>
                </div>
                <div style="display:flex; justify-content:space-between;">
                  <span style="color:#94a3b8;">Booking Ref:</span>
                  <span style="font-family:monospace; color:#cbd5e1;">${active.bookingId} (₹${active.bookingCost})</span>
                </div>
              </div>

              <!-- Dispute Narrative -->
              <div style="margin-bottom:16px;">
                <label style="font-size:0.75rem; color:#94a3b8; font-weight:700; text-transform:uppercase; display:block; margin-bottom:6px;">Customer Statement</label>
                <div style="background:#0f172a; padding:10px; border-radius:6px; font-size:0.85rem; line-height:1.4; color:#cbd5e1; border-left:3px solid #ef4444;">
                  "${active.description}"
                </div>
              </div>

              <!-- SLA Countdown Tracker -->
              ${this.renderSLACountdown(active)}
            </div>

            <!-- Bottom Actions -->
            <div style="margin-top:16px; border-top:1px solid #334155; padding-top:14px;">
              <span style="font-size:0.75rem; color:#94a3b8; text-transform:uppercase; font-weight:700; display:block; margin-bottom:8px;">Arbitration Actions</span>
              <div style="display:flex; gap:8px;">
                <button id="slaCompensateBtn" style="flex:1; background:#059669; color:#fff; border:none; border-radius:4px; padding:8px; font-size:0.8rem; font-weight:600; cursor:pointer;">
                  🎁 Issue Compensation Voucher
                </button>
                <button id="slaResolveBtn" style="flex:1; background:#0284c7; color:#fff; border:none; border-radius:4px; padding:8px; font-size:0.8rem; font-weight:600; cursor:pointer;">
                  ✅ Mark Resolved
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    `;

    this.bindEvents();
  }

  renderComplaintCard(c) {
    const isSelected = c.id === this.selectedComplaintId;
    const border = isSelected ? 'border: 2px solid #ef4444;' : 'border: 1px solid #334155;';
    const remaining = c.targetHours - c.elapsedHours;
    const isBreached = remaining < 0;

    return `
      <div class="sla-card" data-complaint-id="${c.id}" style="background:#1e293b; border-radius:10px; padding:14px; cursor:pointer; ${border} transition:all 0.15s ease;">
        <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:6px;">
          <div>
            <span style="font-size:0.75rem; color:#94a3b8; font-weight:700;">${c.id}</span>
            <h4 style="margin:2px 0 0 0; font-size:0.95rem; color:#f8fafc;">${c.customerName}</h4>
          </div>
          <span style="font-size:0.7rem; font-weight:700; color:${isBreached ? '#ef4444' : '#10b981'}; background:${isBreached ? '#ef444422' : '#10b98122'}; padding:2px 6px; border-radius:4px;">
            ${isBreached ? 'SLA BREACHED' : 'ON TRACK'}
          </span>
        </div>

        <div style="font-size:0.8rem; color:#cbd5e1; margin-bottom:8px;">
          ${c.category.replace(/_/g, ' ')}
        </div>

        <div style="display:flex; justify-content:space-between; font-size:0.75rem; color:#94a3b8;">
          <span>Elapsed: ${c.elapsedHours.toFixed(1)}h / Target: ${c.targetHours.toFixed(1)}h</span>
          <span style="color:${isBreached ? '#ef4444' : '#38bdf8'}; font-weight:700;">
            ${isBreached ? `+${Math.abs(remaining).toFixed(1)}h Over` : `${remaining.toFixed(1)}h Left`}
          </span>
        </div>
      </div>
    `;
  }

  renderSLACountdown(c) {
    const remaining = c.targetHours - c.elapsedHours;
    const pct = Math.min(100, Math.max(0, (c.elapsedHours / c.targetHours) * 100));
    const isBreached = remaining < 0;
    const barColor = isBreached ? '#ef4444' : (pct > 75 ? '#f59e0b' : '#10b981');

    return `
      <div style="background:#0f172a; border-radius:8px; padding:12px; border:1px solid #334155;">
        <div style="display:flex; justify-content:space-between; font-size:0.8rem; margin-bottom:6px;">
          <span style="color:#94a3b8;">SLA Timeline Progress</span>
          <span style="color:${barColor}; font-weight:700;">${pct.toFixed(0)}% Elapsed</span>
        </div>
        <div style="background:#1e293b; height:8px; border-radius:4px; overflow:hidden; margin-bottom:8px;">
          <div style="background:${barColor}; width:${pct}%; height:100%;"></div>
        </div>
        <div style="font-size:0.75rem; color:#94a3b8; display:flex; justify-content:space-between;">
          <span>Target Window: ${c.targetHours.toFixed(1)} Hours</span>
          <span style="color:${isBreached ? '#ef4444' : '#34d399'}; font-weight:600;">
            ${isBreached ? '⚠️ Auto-Promoted to Operations Head' : 'Assigned: Level 1 Supervisor'}
          </span>
        </div>
      </div>
    `;
  }

  getSeverityBadgeColor(sev) {
    switch (sev) {
      case 'CRITICAL': return '#dc2626';
      case 'HIGH': return '#ea580c';
      case 'MEDIUM': return '#d97706';
      default: return '#475569';
    }
  }

  bindEvents() {
    this.container.querySelectorAll('.sla-card').forEach(card => {
      card.addEventListener('click', () => {
        this.selectedComplaintId = card.getAttribute('data-complaint-id');
        this.render();
      });
    });

    const searchInput = this.container.querySelector('#slaSearchInput');
    if (searchInput) {
      searchInput.addEventListener('input', e => {
        this.searchQuery = e.target.value;
        this.render();
      });
    }

    const sevFilter = this.container.querySelector('#slaSeverityFilter');
    if (sevFilter) {
      sevFilter.addEventListener('change', e => {
        this.filterSeverity = e.target.value;
        this.render();
      });
    }

    const compensateBtn = this.container.querySelector('#slaCompensateBtn');
    if (compensateBtn) {
      compensateBtn.addEventListener('click', () => {
        const active = this.getActiveComplaint();
        const voucher = active.severity === 'CRITICAL' ? 'FIX-SLA-REPAIR-500' : 'FIX-SLA-REPAIR-250';
        alert(`Compensation voucher ${voucher} (₹250 - ₹500 wallet credit) issued to ${active.customerName}.`);
      });
    }

    const resolveBtn = this.container.querySelector('#slaResolveBtn');
    if (resolveBtn) {
      resolveBtn.addEventListener('click', () => {
        const active = this.getActiveComplaint();
        active.status = 'RESOLVED';
        this.render();
        alert(`Complaint ${active.id} marked as RESOLVED with customer sign-off.`);
      });
    }

    const sweepBtn = this.container.querySelector('#slaSweepBtn');
    if (sweepBtn) {
      sweepBtn.addEventListener('click', () => {
        alert('Automated SLA sweep complete. 1 complaint escalated to Operations Head.');
      });
    }
  }

  startCountdownLoop() {
    setInterval(() => {
      this.complaints.forEach(c => {
        if (c.status !== 'RESOLVED') {
          c.elapsedHours += 0.01;
        }
      });
    }, 10000);
  }
}

// Attach to window
if (typeof window !== 'undefined') {
  window.ComplaintSLAEscalationWorkbench = ComplaintSLAEscalationWorkbench;
}
