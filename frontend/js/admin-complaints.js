/**
 * Admin Dispute & Grievance Resolution Workbench Controller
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

  function statusBadge(status) {
    const s = (status || 'OPEN').toUpperCase();
    if (s === 'RESOLVED') return '<span class="badge bg-success-subtle text-success fw-bold">RESOLVED</span>';
    if (s === 'ESCALATED') return '<span class="badge bg-danger text-white fw-bold">ESCALATED</span>';
    if (s === 'INVESTIGATING') return '<span class="badge bg-info-subtle text-info fw-bold">INVESTIGATING</span>';
    return '<span class="badge bg-warning-subtle text-warning fw-bold">' + esc(s) + '</span>';
  }

  function severityBadge(sla) {
    if (!sla) return '<span class="badge bg-secondary">STANDARD</span>';
    const sev = (sla.severity || 'MEDIUM').toUpperCase();
    const cls = sev === 'CRITICAL' ? 'bg-danger text-white' : sev === 'HIGH' ? 'bg-warning text-dark' : 'bg-secondary text-white';
    const breachNote = sla.is_breached ? ' (BREACHED)' : ` (${sla.remaining_hours}h left)`;
    return `<span class="badge ${cls}">${esc(sev)}</span><div class="small text-muted mt-1">${esc(sla.current_escalation_level || '')}${esc(breachNote)}</div>`;
  }

  async function loadComplaints() {
    const status = document.getElementById('complaintStatusFilter')?.value || 'ALL';
    const tbody = document.getElementById('complaintWorkbenchTbody');
    const label = document.getElementById('complaintsLoadedLabel');

    try {
      const qs = status && status !== 'ALL' ? `?status=${encodeURIComponent(status)}` : '';
      const res = await FCAPI.get(`/complaints${qs}`);
      const data = res?.data || {};
      const items = data.complaints || [];
      const summary = data.summary || {};

      document.getElementById('kpiTotalComplaints').textContent = summary.total ?? items.length;
      document.getElementById('kpiOpenComplaints').textContent = summary.open_active ?? 0;
      document.getElementById('kpiEscalatedComplaints').textContent = summary.escalated ?? 0;
      document.getElementById('kpiBreachedComplaints').textContent = summary.sla_breached ?? 0;
      if (label) label.textContent = `${items.length} ticket(s) synced`;

      if (!items.length) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center py-4 text-muted">No dispute tickets match this filter.</td></tr>';
        return;
      }

      tbody.innerHTML = items.map((c) => {
        const voucherInfo = c.compensation_voucher
          ? `<div class="small text-success mt-1">Voucher: ${esc(c.compensation_voucher.voucher_code)}</div>`
          : '';
        return `
          <tr>
            <td><strong class="font-monospace text-primary">${esc(c.id)}</strong><div class="small text-muted">${esc(c.booking_id)}</div></td>
            <td>${esc(c.customer_name || 'Customer #' + c.customer_id)}</td>
            <td>${esc(c.technician_name || 'Unassigned')}</td>
            <td><span class="badge bg-light text-dark border">${esc(c.category)}</span></td>
            <td>${severityBadge(c.sla_performance)}</td>
            <td>${statusBadge(c.status)}${voucherInfo}</td>
            <td class="text-end">
              <div class="btn-group btn-group-sm">
                <button type="button" class="btn btn-outline-secondary" data-action="binder" data-id="${esc(c.id)}">Binder</button>
                <button type="button" class="btn btn-outline-primary" data-action="respond" data-id="${esc(c.id)}">Respond</button>
                ${c.status !== 'RESOLVED' ? `
                  <button type="button" class="btn btn-outline-danger" data-action="escalate" data-id="${esc(c.id)}">Escalate</button>
                  <button type="button" class="btn btn-outline-success" data-action="resolve" data-id="${esc(c.id)}">Resolve</button>
                ` : ''}
              </div>
            </td>
          </tr>
        `;
      }).join('');
    } catch (err) {
      if (tbody) tbody.innerHTML = `<tr><td colspan="7" class="text-center py-4 text-danger">${esc(err.message || 'Failed to load complaints')}</td></tr>`;
    }
  }

  async function loadDisputes() {
    const tbody = document.getElementById('arbitrationDisputesTbody');
    const label = document.getElementById('disputesLoadedLabel');
    if (!tbody) return;

    try {
      const res = await FCAPI.get('/disputes');
      const items = res?.data?.disputes || res?.data || [];
      if (label) label.textContent = `${items.length} formal dispute(s)`;
      if (!items.length) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center py-3 text-muted">No formal arbitration disputes filed.</td></tr>';
        return;
      }
      tbody.innerHTML = items.map((d) => `
        <tr>
          <td><strong class="font-monospace">${esc(d.dispute_id)}</strong></td>
          <td>${esc(d.booking_id)}</td>
          <td>${esc(d.dispute_type)}</td>
          <td>INR ${Number(d.claimed_amount || 0).toFixed(2)}</td>
          <td><span class="badge bg-warning text-dark">${esc(d.severity)}</span></td>
          <td>${statusBadge(d.status)}</td>
        </tr>
      `).join('');
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="6" class="text-center py-3 text-muted">${esc(err.message || 'Unable to load arbitration disputes')}</td></tr>`;
    }
  }

  async function openEvidenceBinder(complaintId) {
    const body = document.getElementById('evidenceBinderBody');
    const modalEl = document.getElementById('evidenceBinderModal');
    if (!body || !modalEl) return;

    body.innerHTML = '<div class="text-center py-4 text-muted">Assembling evidence binder...</div>';
    bootstrap.Modal.getOrCreateInstance(modalEl).show();

    try {
      const res = await FCAPI.get(`/complaints/${encodeURIComponent(complaintId)}/evidence-binder`);
      const b = res?.data || {};
      const updatesHtml = (b.audit_trail || []).map((u) => `
        <li class="list-group-item">
          <div class="small text-muted">${esc(u.timestamp)} ${u.status_change ? '• ' + esc(u.status_change) : ''}</div>
          <div>${esc(u.message)}</div>
        </li>
      `).join('') || '<li class="list-group-item text-muted">No updates logged yet.</li>';

      body.innerHTML = `
        <div class="mb-3">
          <div class="fw-bold">Binder ID: <span class="font-monospace">${esc(b.evidence_binder_id)}</span></div>
          <div class="small text-muted">Recommendation: ${esc(b.arbitration_recommendation)}</div>
        </div>
        <div class="row g-3 mb-3">
          <div class="col-md-6">
            <div class="p-3 bg-light rounded">
              <div class="fw-semibold">Customer</div>
              <div>${esc(b.customer?.name)} (${esc(b.customer?.phone)})</div>
              <div class="small text-muted">Tier: ${esc(b.customer?.loyalty_tier)}</div>
            </div>
          </div>
          <div class="col-md-6">
            <div class="p-3 bg-light rounded">
              <div class="fw-semibold">Technician &amp; Booking</div>
              <div>${esc(b.technician?.name)} • Rating ${esc(b.technician?.rating)}</div>
              <div class="small text-muted">${esc(b.booking_details?.device_category)} (${esc(b.booking_details?.status)})</div>
            </div>
          </div>
        </div>
        <h6 class="fw-bold">Audit Timeline</h6>
        <ul class="list-group">${updatesHtml}</ul>
      `;
    } catch (err) {
      body.innerHTML = `<div class="alert alert-danger">${esc(err.message || 'Unable to load evidence binder')}</div>`;
    }
  }

  async function handleAction(action, id) {
    if (action === 'binder') {
      await openEvidenceBinder(id);
      return;
    }
    if (action === 'respond') {
      const message = window.prompt(`Enter official response for ${id}:`, 'Operations desk reviewing technician service logs.');
      if (!message) return;
      await FCAPI.post(`/complaints/${encodeURIComponent(id)}/update`, { message, status_change: 'INVESTIGATING' });
      FCUtils.showToast(`Response recorded on ${id}`, 'success');
      await loadComplaints();
      return;
    }
    if (action === 'escalate') {
      const reason = window.prompt(`Escalation reason for ${id}:`, 'SLA breach or critical quality hazard');
      if (!reason) return;
      await FCAPI.post(`/complaints/${encodeURIComponent(id)}/escalate`, { reason });
      FCUtils.showToast(`Ticket ${id} escalated cleanly`, 'warning');
      await loadComplaints();
      return;
    }
    if (action === 'resolve') {
      const notes = window.prompt(`Resolution notes for ${id}:`, 'Verified technician remediation and issued courtesy SLA voucher.');
      if (!notes) return;
      await FCAPI.post(`/complaints/${encodeURIComponent(id)}/resolve`, {
        resolution_notes: notes,
        issue_compensation: true,
      });
      FCUtils.showToast(`Ticket ${id} resolved with SLA compensation`, 'success');
      await loadComplaints();
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    document.getElementById('complaintStatusFilter')?.addEventListener('change', loadComplaints);
    document.getElementById('refreshComplaintsBtn')?.addEventListener('click', () => {
      loadComplaints();
      loadDisputes();
    });
    document.getElementById('runSlaSweepBtn')?.addEventListener('click', async () => {
      try {
        const res = await FCAPI.post('/complaints/sla-sweep', {});
        const d = res?.data || {};
        FCUtils.showToast(
          `SLA Sweep checked ${d.total_open_checked ?? 0} tickets (${d.promoted_to_escalated ?? 0} escalated).`,
          'info'
        );
        await loadComplaints();
      } catch (err) {
        FCUtils.showToast(err.message || 'SLA sweep failed', 'danger');
      }
    });
    document.getElementById('complaintWorkbenchTbody')?.addEventListener('click', (event) => {
      const btn = event.target.closest('button[data-action]');
      if (!btn) return;
      handleAction(btn.getAttribute('data-action'), btn.getAttribute('data-id')).catch((err) => {
        FCUtils.showToast(err.message || 'Action failed', 'danger');
      });
    });

    loadComplaints();
    loadDisputes();
  });
})();
