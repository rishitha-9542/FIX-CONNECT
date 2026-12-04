/**
 * Admin SLA Command Center & Fraud Watchdog Controller
 */

(function () {
  const esc = (val) => {
    const str = val === null || val === undefined ? '' : String(val);
    return str
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  };

  async function loadSlaDashboard() {
    const tbody = document.getElementById('slaIncidentsTbody');
    try {
      const res = await FCAPI.get('/analytics/sla-monitor');
      const data = res?.data || {};
      const summary = data.summary || {};
      const incidents = data.incidents || [];

      document.getElementById('slaCompliancePct').textContent = `${summary.compliance_rate_percent ?? 100}%`;
      document.getElementById('slaAvgDelay').textContent = `${summary.avg_recorded_delay_mins ?? 0} mins`;
      document.getElementById('slaOpenAlerts').textContent = summary.open_alerts ?? 0;
      document.getElementById('slaCreditsTotal').textContent = `INR ${Number(summary.credits_disbursed_inr || 0).toFixed(2)}`;

      if (!incidents.length) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center py-4 text-muted">No SLA arrival alerts recorded.</td></tr>';
        return;
      }

      tbody.innerHTML = incidents.map((inc) => `
        <tr>
          <td class="font-monospace fw-bold">${esc(inc.incident_id)}</td>
          <td class="font-monospace">${esc(inc.booking_id)}</td>
          <td>Tech #${esc(inc.technician_id)}</td>
          <td>${esc(inc.delay_minutes)} mins</td>
          <td><span class="badge ${inc.is_sla_breach ? 'bg-danger' : 'bg-info'}">${esc(inc.breach_type)}</span></td>
          <td><span class="badge bg-light text-dark border">${esc(inc.status)}</span></td>
          <td class="text-end">
            ${inc.status !== 'RESOLVED' ? `<button type="button" class="btn btn-sm btn-outline-success" data-resolve-sla="${esc(inc.incident_id)}">Resolve</button>` : '<span class="text-muted small">Resolved</span>'}
          </td>
        </tr>
      `).join('');
    } catch (err) {
      if (tbody) tbody.innerHTML = `<tr><td colspan="7" class="text-center py-4 text-danger">${esc(err.message || 'Failed to load SLA monitor')}</td></tr>`;
    }
  }

  async function loadFraudIncidents() {
    const tbody = document.getElementById('fraudIncidentsTbody');
    if (!tbody) return;
    try {
      const res = await FCAPI.get('/analytics/fraud-incidents');
      const items = res?.data?.incidents || [];
      if (!items.length) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center py-4 text-muted">No marketplace fraud anomalies detected.</td></tr>';
        return;
      }
      tbody.innerHTML = items.map((f) => `
        <tr>
          <td class="font-monospace fw-bold">${esc(f.incident_id)}</td>
          <td><span class="badge ${f.risk_level === 'CRITICAL_BLOCK' ? 'bg-danger' : 'bg-warning text-dark'}">${esc(f.risk_level)}</span></td>
          <td>${esc(f.rule_triggered)}</td>
          <td>${esc(f.booking_id || '-')} (Tech #${esc(f.actor_id)})</td>
          <td><span class="badge bg-light text-dark border">${esc(f.review_status || 'OPEN')}</span></td>
          <td class="text-end">
            ${(f.review_status || 'OPEN') === 'OPEN' ? `
              <div class="btn-group btn-group-sm">
                <button type="button" class="btn btn-outline-success" data-fraud-id="${esc(f.incident_id)}" data-fraud-status="CLEARED">Clear</button>
                <button type="button" class="btn btn-outline-danger" data-fraud-id="${esc(f.incident_id)}" data-fraud-status="CONFIRMED_BLOCK">Block</button>
              </div>
            ` : ''}
          </td>
        </tr>
      `).join('');
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="6" class="text-center py-4 text-danger">${esc(err.message || 'Unable to load fraud alerts')}</td></tr>`;
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    document.getElementById('logDelayForm')?.addEventListener('submit', async (event) => {
      event.preventDefault();
      const bookingId = document.getElementById('delayBookingId').value.trim();
      const technicianId = Number(document.getElementById('delayTechId').value || 1);
      const customerId = Number(document.getElementById('delayCustomerId').value || 1);
      const delayMinutes = Number(document.getElementById('delayMinutes').value || 0);
      const reason = document.getElementById('delayReason').value.trim() || 'Operational dispatch delay';
      if (!bookingId) return;

      await FCAPI.post('/analytics/sla-monitor/delays', {
        booking_id: bookingId,
        technician_id: technicianId,
        customer_id: customerId,
        delay_minutes: delayMinutes,
        reason,
      });
      FCUtils.showToast('SLA arrival metric recorded', 'success');
      await loadSlaDashboard();
    });

    document.addEventListener('click', async (event) => {
      const slaBtn = event.target.closest('button[data-resolve-sla]');
      if (slaBtn) {
        const id = slaBtn.getAttribute('data-resolve-sla');
        await FCAPI.post(`/analytics/sla-monitor/${encodeURIComponent(id)}/resolve`, {});
        FCUtils.showToast(`SLA incident ${id} resolved`, 'success');
        await loadSlaDashboard();
        return;
      }

      const fraudBtn = event.target.closest('button[data-fraud-id]');
      if (fraudBtn) {
        const id = fraudBtn.getAttribute('data-fraud-id');
        const status = fraudBtn.getAttribute('data-fraud-status');
        await FCAPI.post(`/analytics/fraud-incidents/${encodeURIComponent(id)}/review`, { review_status: status });
        FCUtils.showToast(`Fraud alert ${id} marked ${status}`, 'info');
        await loadFraudIncidents();
      }
    });

    loadSlaDashboard();
    loadFraudIncidents();
  });
})();
