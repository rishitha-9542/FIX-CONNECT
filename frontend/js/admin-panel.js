/**
 * FIXCONNECT - Admin Console & Governance Controller (frontend/js/admin-panel.js)
 * Manages technician verification queue, audit trail explorer, and platform KPI monitors.
 * STRICT ZERO EXTERNAL API DEPENDENCY.
 */

class AdminPanelController {
  constructor() {
    this.technicians = [];
    this.auditLogs = [];
    this.init();
  }

  async init() {
    await this.fetchTechnicians();
    this.renderVerificationQueue();
    await this.fetchAuditLogs();
    this.renderAuditLogsTable();
  }

  async fetchTechnicians() {
    try {
      if (window.FixConnectApi && window.FixConnectApi.admin) {
        const res = await window.FixConnectApi.admin.getTechnicians();
        this.technicians = res.data || [];
      }
    } catch (e) {
      console.warn('[Admin] Sample technician queue fallback');
      this.technicians = [
        {
          id: 4,
          name: 'Ravi Kumar',
          phone: '+91 98490 55667',
          specialty: 'Washing Machine Specialist',
          experience_years: 8,
          base_location: 'Governorpet, Vijayawada',
          verification_status: 'VERIFIED',
          reliability_score: 95
        },
        {
          id: 5,
          name: 'Suresh Babu',
          phone: '+91 98491 11223',
          specialty: 'Refrigerator & Cooling Pro',
          experience_years: 6,
          base_location: 'Benz Circle, Vijayawada',
          verification_status: 'PENDING_APPROVAL',
          reliability_score: 90
        }
      ];
    }
  }

  renderVerificationQueue() {
    const tbody = document.getElementById('adminVerificationTable');
    if (!tbody) return;

    tbody.innerHTML = this.technicians.map(t => {
      const isVerified = t.verification_status === 'VERIFIED';
      return `
        <tr>
          <td>
            <div class="fw-bold text-dark">${t.name}</div>
            <div class="small text-muted">${t.phone}</div>
          </td>
          <td>
            <div class="small fw-semibold text-dark">${t.specialty}</div>
            <div class="small text-secondary">${t.experience_years} Years Exp • ${t.base_location}</div>
          </td>
          <td>
            <span class="badge ${isVerified ? 'bg-success-subtle text-success border-success-subtle' : 'bg-warning-subtle text-warning-emphasis border-warning-subtle'} border py-1.5 px-2.5">
              ${isVerified ? '<i class="bi bi-patch-check-fill me-1"></i> Verified' : '<i class="bi bi-clock-history me-1"></i> Pending Review'}
            </span>
          </td>
          <td class="font-monospace fw-bold ${t.reliability_score >= 85 ? 'text-success' : 'text-warning'}">
            ${t.reliability_score || 90}/100
          </td>
          <td class="text-end">
            ${!isVerified ? `
              <button class="fc-btn fc-btn-primary fc-btn-sm me-1" onclick="window.fcAdmin.verifyTech(${t.id}, true)">
                Approve
              </button>
              <button class="fc-btn fc-btn-outline fc-btn-sm text-danger border-danger" onclick="window.fcAdmin.verifyTech(${t.id}, false)">
                Reject
              </button>
            ` : `
              <span class="small text-muted">Active Partner</span>
            `}
          </td>
        </tr>
      `;
    }).join('');
  }

  async verifyTech(techId, approve) {
    try {
      if (window.FixConnectApi && window.FixConnectApi.admin) {
        await window.FixConnectApi.admin.verifyTechnician(techId, approve, approve ? 'Trade license verified' : 'Incomplete documentation');
      }
      if (window.FCUtils) {
        window.FCUtils.showToast(approve ? 'Technician approved and activated!' : 'Technician application rejected', approve ? 'success' : 'warning');
      }
      await this.fetchTechnicians();
      this.renderVerificationQueue();
    } catch (err) {
      alert('Verification action notice: ' + err.message);
    }
  }

  async fetchAuditLogs() {
    try {
      if (window.FixConnectApi && window.FixConnectApi.admin) {
        const res = await window.FixConnectApi.admin.getAuditLogs({ limit: 10 });
        this.auditLogs = (res.data && res.data.events) ? res.data.events : [];
      }
    } catch (e) {
      console.warn('[Admin] Sample audit logs fallback');
      this.auditLogs = [
        {
          event_id: 'AUD-20260906-000001',
          timestamp: new Date().toISOString(),
          user_role: 'CUSTOMER',
          action: 'CUSTOMER_REGISTRATION_SUCCESS',
          resource_type: 'USER_ACCOUNT',
          severity: 'INFO'
        }
      ];
    }
  }

  renderAuditLogsTable() {
    const tbody = document.getElementById('adminAuditLogsTable');
    if (!tbody) return;

    tbody.innerHTML = this.auditLogs.map(log => `
      <tr>
        <td class="font-monospace small text-primary">${log.event_id}</td>
        <td class="small text-muted">${log.timestamp ? log.timestamp.substring(11, 19) : 'Live'}</td>
        <td><span class="badge bg-light text-dark border small">${log.user_role || 'SYSTEM'}</span></td>
        <td><strong class="small text-dark font-monospace">${log.action}</strong></td>
        <td>
          <span class="badge ${log.severity === 'CRITICAL' ? 'bg-danger' : (log.severity === 'WARNING' ? 'bg-warning text-dark' : 'bg-secondary-subtle text-secondary')} small">
            ${log.severity}
          </span>
        </td>
      </tr>
    `).join('');
  }
}

document.addEventListener('DOMContentLoaded', () => {
  window.fcAdmin = new AdminPanelController();
});
