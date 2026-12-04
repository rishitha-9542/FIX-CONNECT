/**
 * FIXCONNECT - Unified Admin Operations Console Controller
 * Wires Admin Dashboard, Customers, Technicians, Bookings, Knowledge Base,
 * Reliability Enforcement, and Platform Settings to live /api/admin endpoints.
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

  window.handleAdminLogout = async function handleAdminLogout(event) {
    if (event) event.preventDefault();
    try {
      await FixConnectApi.auth.logout();
    } catch (err) {
      console.warn('Logout error:', err);
    }
    window.location.href = '../auth/admin-login.html';
  };
  window.handleLogout = window.handleAdminLogout;

  // =========================================================================
  // 1. Admin Dashboard
  // =========================================================================
  async function initAdminDashboard() {
    const kpiCust = document.getElementById('adminKpiCustomers');
    if (!kpiCust) return;

    const auth = await FixConnectApi.auth.requireAuth('ADMIN');
    if (!auth) return;

    const adminNameEl = document.getElementById('sideAdminName');
    if (adminNameEl && auth.user) adminNameEl.textContent = auth.user.name || 'Platform Admin';

    try {
      const res = await FixConnectApi.admin.getDashboard();
      const data = res?.data || {};
      const kpis = data.kpis || {};
      const analytics = data.analytics || {};

      kpiCust.textContent = kpis.total_customers ?? 0;
      const setVal = (id, v) => {
        const el = document.getElementById(id);
        if (el) el.textContent = v;
      };
      setVal('adminKpiTechnicians', kpis.total_technicians ?? 0);
      setVal('adminKpiTechSub', `${kpis.active_technicians ?? kpis.total_technicians ?? 0} active across zone`);
      setVal('adminKpiActiveBookings', kpis.active_bookings ?? 0);
      setVal('adminKpiCompletedRepairs', kpis.completed_repairs ?? 0);
      setVal('adminKpiPendingVerif', kpis.pending_verifications ?? 0);
      setVal('adminKpiOpenComplaints', kpis.open_complaints ?? 0);
      setVal('adminKpiNoShows', kpis.total_no_shows ?? 0);
      setVal('adminKpiRevenue', `INR ${Number(kpis.total_revenue || 0).toLocaleString('en-IN')}`);

      const recentBody = document.getElementById('adminRecentBookingsTbody');
      if (recentBody) {
        const rows = data.recent_bookings || [];
        recentBody.innerHTML = rows.length
          ? rows.map((b) => `
              <tr>
                <td class="font-monospace fw-bold text-primary">${esc(b.id)}</td>
                <td>${esc(b.customer_name || 'Customer')}</td>
                <td>${esc(b.technician_name || 'Unassigned')}</td>
                <td>${esc(b.device_category)}</td>
                <td><span class="badge bg-primary-subtle text-primary">${esc(b.status)}</span></td>
              </tr>
            `).join('')
          : '<tr><td colspan="5" class="text-center py-4 text-muted">No live bookings recorded yet.</td></tr>';
      }

      const urgentBox = document.getElementById('adminUrgentQueue');
      if (urgentBox) {
        const complaints = data.open_complaints || [];
        const badge = document.getElementById('adminActionBadge');
        const pendingVer = Number(kpis.pending_verifications || 0);
        if (badge) badge.textContent = `${complaints.length + (pendingVer > 0 ? 1 : 0)} Actionable`;

        const cards = [];
        if (pendingVer > 0) {
          cards.push(`
            <div class="p-3 rounded bg-light border">
              <div class="d-flex justify-content-between mb-1">
                <strong class="text-warning-emphasis small">Pending Technician KYC</strong>
                <span class="badge bg-warning text-dark">${pendingVer}</span>
              </div>
              <p class="small text-secondary mb-2">${pendingVer} technician verification application(s) awaiting approval.</p>
              <a href="technicians.html" class="fc-btn fc-btn-primary fc-btn-sm py-1">Open Verification Queue &rarr;</a>
            </div>
          `);
        }
        complaints.forEach((c) => {
          cards.push(`
            <div class="p-3 rounded bg-light border">
              <div class="d-flex justify-content-between mb-1">
                <strong class="text-danger small">${esc(c.complaint_type || 'SLA Escalation')}</strong>
                <span class="text-muted small">${esc(c.status)}</span>
              </div>
              <p class="small text-secondary mb-2">${esc(c.description || '')}</p>
              <a href="complaints.html" class="fc-btn fc-btn-outline fc-btn-sm py-1">Review Dispute &rarr;</a>
            </div>
          `);
        });
        urgentBox.innerHTML = cards.length
          ? cards.join('')
          : '<div class="p-3 rounded bg-light border text-muted small">All SLA queues and KYC approvals are clear.</div>';
      }

      if (window.FCMockCharts) {
        const trend = analytics.booking_trend || { labels: ['Current'], values: [0] };
        FCMockCharts.renderAreaChart('chartVolumeTrend', trend.values, trend.labels);
        const dist = analytics.category_distribution || [];
        FCMockCharts.renderDonutChart(
          'chartCategoryDonut',
          dist.length ? dist : [{ label: 'No Bookings', value: 1, color: '#cbd5e1' }]
        );
      }
    } catch (err) {
      FCUtils.showToast(err.message || 'Unable to load admin dashboard', 'danger');
    }
  }

  // =========================================================================
  // 2. Customers Management
  // =========================================================================
  let cachedCustomers = [];

  function renderCustomers(list) {
    const tbody = document.getElementById('custTableBody');
    if (!tbody) return;
    const countEl = document.getElementById('custCountText');
    if (countEl) countEl.textContent = `Showing ${list.length} registered accounts`;

    if (!list.length) {
      tbody.innerHTML = '<tr><td colspan="6" class="text-center py-4 text-muted">No matching customers found.</td></tr>';
      return;
    }

    tbody.innerHTML = list.map((c) => {
      const status = (c.status || 'ACTIVE').toUpperCase();
      const isSuspended = status !== 'ACTIVE';
      const initials = (c.name || 'CU').split(/\s+/).map((w) => w[0]).join('').slice(0, 2).toUpperCase();
      return `
        <tr>
          <td>
            <div class="d-flex align-items-center gap-2">
              <div class="fc-user-avatar">${esc(initials)}</div>
              <div>
                <strong class="text-dark d-block">${esc(c.name)}</strong>
                <span class="text-muted small font-monospace">CUST-${esc(c.id)}</span>
              </div>
            </div>
          </td>
          <td>
            <div class="small">${esc(c.email)}</div>
            <div class="text-muted small">${esc(c.phone)}</div>
          </td>
          <td>
            <div class="small">${esc(c.area || c.city || 'Vijayawada')}</div>
            <div class="text-muted small">Pincode: ${esc(c.pincode || '')}</div>
          </td>
          <td><span class="badge bg-light text-dark border">${esc(c.bookings_count ?? 0)} Bookings</span></td>
          <td><span class="badge ${isSuspended ? 'bg-danger-subtle text-danger' : 'bg-success-subtle text-success'}">${esc(status)}</span></td>
          <td class="text-end">
            <div class="btn-group btn-group-sm">
              <button type="button" class="btn btn-outline-secondary" data-view-cust="${c.id}">View</button>
              <button type="button" class="btn ${isSuspended ? 'btn-outline-success' : 'btn-outline-danger'}" data-toggle-cust="${c.id}" data-next-status="${isSuspended ? 'ACTIVE' : 'SUSPENDED'}">
                ${isSuspended ? 'Activate' : 'Suspend'}
              </button>
            </div>
          </td>
        </tr>
      `;
    }).join('');
  }

  function applyCustomerFilters() {
    const q = (document.getElementById('custSearchInput')?.value || '').trim().toLowerCase();
    const st = (document.getElementById('custStatusFilter')?.value || 'all').toUpperCase();
    const filtered = cachedCustomers.filter((c) => {
      const status = (c.status || 'ACTIVE').toUpperCase();
      if (st !== 'ALL' && status !== st) return false;
      if (q) {
        const hay = `${c.name} ${c.email} ${c.phone} ${c.area} ${c.pincode}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
    renderCustomers(filtered);
  }

  async function initCustomersPage() {
    const tbody = document.getElementById('custTableBody');
    if (!tbody) return;
    const auth = await FixConnectApi.auth.requireAuth('ADMIN');
    if (!auth) return;

    try {
      const res = await FixConnectApi.admin.getCustomers();
      cachedCustomers = res?.data || [];
      applyCustomerFilters();
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="6" class="text-center py-4 text-danger">${esc(err.message || 'Failed to load customers')}</td></tr>`;
    }
  }

  // =========================================================================
  // 3. Technicians & Verification Governance
  // =========================================================================
  let cachedTechnicians = [];

  function renderTechnicians(list) {
    const tbody = document.getElementById('adminTechTbody');
    if (!tbody) return;
    if (!list.length) {
      tbody.innerHTML = '<tr><td colspan="9" class="text-center py-4 text-muted">No matching technicians found.</td></tr>';
      return;
    }

    tbody.innerHTML = list.map((t) => `
      <tr>
        <td>
          <div class="d-flex align-items-center gap-2">
            <img src="${esc(t.avatar_url || '')}" class="rounded-circle" style="width:36px; height:36px; object-fit:cover; border:2px solid #2563eb;">
            <div>
              <strong class="text-dark d-block">${esc(t.name)}</strong>
              <span class="text-muted small">${esc(t.base_area)}, ${esc(t.city)}</span>
            </div>
          </div>
        </td>
        <td>
          <span class="badge ${t.is_verified ? 'bg-success text-white' : 'bg-warning text-dark'}">
            ${esc(t.verification_status || (t.is_verified ? 'VERIFIED' : 'PENDING'))}
          </span>
        </td>
        <td><span class="badge bg-light text-dark border">${esc(t.specialty)}</span></td>
        <td><strong class="text-warning">${Number(t.rating || 5).toFixed(1)}</strong></td>
        <td><span class="badge bg-primary-subtle text-primary fw-bold">${esc(t.reliability_score)}/100</span></td>
        <td><strong>${esc(t.completed_jobs)}</strong></td>
        <td><span class="badge ${t.no_shows === 0 ? 'bg-success-subtle text-success' : 'bg-danger-subtle text-danger'}">${esc(t.no_shows)} No-Shows</span></td>
        <td><span class="badge ${t.status === 'ACTIVE' ? 'bg-success-subtle text-success' : (t.status === 'BLOCKED' ? 'bg-danger text-white' : 'bg-warning-subtle text-warning')}">${esc(t.status)}</span></td>
        <td class="text-end">
          <div class="btn-group btn-group-sm">
            ${!t.is_verified ? `<button type="button" class="btn btn-outline-success" data-verify-tech="${t.id}" data-approve="true">Verify</button>` : ''}
            ${t.status !== 'ACTIVE' ? `<button type="button" class="btn btn-outline-primary" data-tech-status="${t.id}" data-status="ACTIVE">Activate</button>` : `<button type="button" class="btn btn-outline-warning" data-tech-status="${t.id}" data-status="SUSPENDED">Suspend</button>`}
            <button type="button" class="btn btn-outline-danger" data-tech-status="${t.id}" data-status="BLOCKED">Block</button>
          </div>
        </td>
      </tr>
    `).join('');
  }

  async function initTechniciansPage() {
    const tbody = document.getElementById('adminTechTbody');
    if (!tbody) return;
    const auth = await FixConnectApi.auth.requireAuth('ADMIN');
    if (!auth) return;

    try {
      const res = await FixConnectApi.admin.getTechnicians();
      cachedTechnicians = res?.data || [];
      renderTechnicians(cachedTechnicians);
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="9" class="text-center py-4 text-danger">${esc(err.message || 'Failed to load technicians')}</td></tr>`;
    }
  }

  // =========================================================================
  // 4. Master Bookings Ledger
  // =========================================================================
  async function loadAdminBookings() {
    const tbody = document.getElementById('masterBookingsTbody');
    if (!tbody) return;

    const q = document.getElementById('bSearch')?.value.trim() || '';
    const status = document.getElementById('bStatusFilter')?.value || 'all';
    const paymentStatus = document.getElementById('bPayFilter')?.value || 'all';

    try {
      const res = await FCAPI.get('/admin/bookings', {
        q: q || undefined,
        status: status !== 'all' ? status : undefined,
        payment_status: paymentStatus !== 'all' ? paymentStatus : undefined,
      });
      const list = res?.data?.bookings || [];
      const totalBadge = document.getElementById('adminTotalBookingsBadge');
      if (totalBadge) totalBadge.textContent = `Total Bookings: ${res?.data?.total ?? list.length}`;

      if (!list.length) {
        tbody.innerHTML = '<tr><td colspan="9" class="text-center py-4 text-muted">No bookings match the current filter.</td></tr>';
        return;
      }

      tbody.innerHTML = list.map((b) => `
        <tr>
          <td><strong class="font-monospace text-primary">${esc(b.id)}</strong></td>
          <td>
            <div class="fw-bold text-dark">${esc(b.customer_name || 'Customer')}</div>
            <div class="text-muted small">${esc(b.customer_area || '')}</div>
          </td>
          <td><span class="small fw-semibold text-dark">${esc(b.technician_name || 'Unassigned')}</span></td>
          <td><span class="badge bg-light text-dark border">${esc(b.device_category)}</span></td>
          <td><div class="text-truncate small text-secondary" style="max-width: 180px;">${esc(b.problem_description)}</div></td>
          <td>
            <div class="small fw-bold">${esc(b.booking_date)}</div>
            <div class="text-muted small">${esc(b.time_slot)}</div>
          </td>
          <td><span class="badge bg-primary-subtle text-primary">${esc(b.status)}</span></td>
          <td><span class="badge ${b.payment_status === 'COMPLETED' ? 'bg-success text-white' : 'bg-warning text-dark'}">${esc(b.payment_status || 'PENDING')}</span></td>
          <td class="text-end">
            ${!['COMPLETED', 'CANCELLED', 'REPAIR_DEFERRED'].includes(b.status) ? `
              <div class="btn-group btn-group-sm">
                <button type="button" class="btn btn-outline-primary" data-reassign-booking="${esc(b.id)}">Reassign</button>
                <button type="button" class="btn btn-outline-danger" data-cancel-booking="${esc(b.id)}">Cancel</button>
              </div>
            ` : '<span class="small text-muted">Closed</span>'}
          </td>
        </tr>
      `).join('');
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="9" class="text-center py-4 text-danger">${esc(err.message || 'Failed to load bookings')}</td></tr>`;
    }
  }

  async function initBookingsPage() {
    const tbody = document.getElementById('masterBookingsTbody');
    if (!tbody) return;
    const auth = await FixConnectApi.auth.requireAuth('ADMIN');
    if (!auth) return;

    await loadAdminBookings();
    try {
      const tRes = await FixConnectApi.admin.getTechnicians();
      const techs = (tRes?.data || []).filter((t) => t.status === 'ACTIVE');
      const select = document.getElementById('reassignTechSelect');
      if (select) {
        select.innerHTML = techs
          .map((t) => `<option value="${t.id}">${esc(t.name)} (${esc(t.base_area)} • ${esc(t.specialty)})</option>`)
          .join('');
      }
    } catch (_) {
      // Optional dropdown enrichment
    }
  }

  // =========================================================================
  // 5. Knowledge Base Taxonomy
  // =========================================================================
  async function initKnowledgeBasePage() {
    const tbody = document.getElementById('taxonomyTbody');
    if (!tbody) return;
    const auth = await FixConnectApi.auth.requireAuth('ADMIN');
    if (!auth) return;

    try {
      const res = await FixConnectApi.admin.getKnowledgeBase();
      const problems = res?.data?.problems || [];
      if (!problems.length) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center py-4 text-muted">No diagnostic rules defined yet.</td></tr>';
        return;
      }
      tbody.innerHTML = problems.map((p) => `
        <tr>
          <td><span class="badge bg-primary-subtle text-primary">${esc(p.category_name || 'Appliance')}</span></td>
          <td><strong class="text-dark">${esc(p.symptom)}</strong></td>
          <td class="small text-secondary">${esc((p.possible_causes || []).join(', '))}</td>
          <td class="small text-secondary">${esc((p.basic_checks || []).join(', '))}</td>
          <td><span class="badge ${p.severity === 'HIGH' || p.severity === 'CRITICAL' ? 'bg-danger text-white' : 'bg-warning text-dark'}">${esc(p.severity)}</span></td>
          <td class="text-end">
            <button type="button" class="btn btn-sm btn-outline-danger" data-delete-kb="${p.id}">Delete</button>
          </td>
        </tr>
      `).join('');
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="6" class="text-center py-4 text-danger">${esc(err.message || 'Unable to load knowledge base')}</td></tr>`;
    }
  }

  // =========================================================================
  // 6. Reliability Monitoring
  // =========================================================================
  async function initReliabilityPage() {
    const tbody = document.getElementById('adminRelTableBody');
    if (!tbody) return;
    const auth = await FixConnectApi.auth.requireAuth('ADMIN');
    if (!auth) return;

    try {
      const res = await FixConnectApi.admin.getTechnicians();
      const techs = res?.data || [];
      tbody.innerHTML = techs.map((t) => `
        <tr>
          <td>
            <div class="d-flex align-items-center gap-2">
              <img src="${esc(t.avatar_url || '')}" class="rounded-circle" style="width:32px; height:32px; object-fit:cover;">
              <div>
                <strong class="text-dark d-block">${esc(t.name)}</strong>
                <span class="small text-muted">Warnings: ${esc(t.warning_count ?? 0)}</span>
              </div>
            </div>
          </td>
          <td><strong class="text-warning">${Number(t.rating || 5).toFixed(1)}</strong></td>
          <td>${esc(t.completed_jobs)}</td>
          <td><span class="badge ${t.no_shows === 0 ? 'bg-success-subtle text-success' : 'bg-danger text-white'}">${esc(t.no_shows)}</span></td>
          <td>${esc(t.cancellations ?? 0)}</td>
          <td><strong>${esc(t.response_rate)}%</strong></td>
          <td><strong class="text-success">${esc(t.on_time_rate)}%</strong></td>
          <td><span class="badge bg-primary text-white fw-bold">${esc(t.reliability_score)} / 100</span></td>
          <td class="text-end">
            <div class="btn-group btn-group-sm">
              <button type="button" class="btn btn-outline-warning" data-rel-tech="${t.id}" data-rel-action="WARN">Warning</button>
              <button type="button" class="btn btn-outline-danger" data-rel-tech="${t.id}" data-rel-action="PENALIZE">-5 Pts</button>
              <button type="button" class="btn btn-outline-secondary" data-rel-tech="${t.id}" data-rel-action="SUSPEND">Suspend</button>
              <button type="button" class="btn btn-outline-dark" data-rel-tech="${t.id}" data-rel-action="BLOCK">Block</button>
            </div>
          </td>
        </tr>
      `).join('');
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="9" class="text-center py-4 text-danger">${esc(err.message || 'Unable to load reliability scores')}</td></tr>`;
    }
  }

  // =========================================================================
  // 7. Platform Settings
  // =========================================================================
  async function initSettingsPage() {
    const inspEl = document.getElementById('cfgInspFee');
    if (!inspEl) return;
    const auth = await FixConnectApi.auth.requireAuth('ADMIN');
    if (!auth) return;

    try {
      const res = await FCAPI.get('/admin/settings');
      const s = res?.data || {};
      document.getElementById('cfgBookingFee').value = s.booking_fee_inr ?? 0;
      inspEl.value = s.inspection_fee_inr ?? 199;
      document.getElementById('cfgWarranty').value = s.warranty_days ?? 30;
      document.getElementById('cfgSLA').value = s.complaint_sla_hours ?? 2;
      document.getElementById('cfgNoShowPen').value = s.no_show_penalty_pts ?? 10;
      document.getElementById('cfgSuspThresh').value = s.auto_suspend_threshold ?? 75;
    } catch (err) {
      FCUtils.showToast(err.message || 'Unable to load platform settings', 'danger');
    }
  }

  async function savePlatformSettings() {
    const payload = {
      booking_fee_inr: 0,
      inspection_fee_inr: Number(document.getElementById('cfgInspFee')?.value || 199),
      warranty_days: Number(document.getElementById('cfgWarranty')?.value || 30),
      complaint_sla_hours: Number(document.getElementById('cfgSLA')?.value || 2),
      no_show_penalty_pts: Number(document.getElementById('cfgNoShowPen')?.value || 10),
      auto_suspend_threshold: Number(document.getElementById('cfgSuspThresh')?.value || 75),
    };
    try {
      await FCAPI.put('/admin/settings', payload);
      FCUtils.showToast('Platform settings persisted to database', 'success');
    } catch (err) {
      FCUtils.showToast(err.message || 'Failed to persist settings', 'danger');
    }
  }

  // Global Event Listeners
  document.addEventListener('DOMContentLoaded', () => {
    let activeReassignBookingId = null;

    document.addEventListener('click', async (event) => {
      const viewCust = event.target.closest('button[data-view-cust]');
      if (viewCust) {
        const cust = cachedCustomers.find((c) => String(c.id) === viewCust.getAttribute('data-view-cust'));
        if (cust) {
          document.getElementById('vCustName').textContent = cust.name;
          document.getElementById('vCustEmail').textContent = cust.email;
          document.getElementById('vCustPhone').textContent = cust.phone;
          document.getElementById('vCustAddr').textContent = `${cust.address}, ${cust.area} (${cust.pincode})`;
          FCUtils.openModal('custViewModal');
        }
        return;
      }

      const toggleCust = event.target.closest('button[data-toggle-cust]');
      if (toggleCust) {
        const id = toggleCust.getAttribute('data-toggle-cust');
        const nextStatus = toggleCust.getAttribute('data-next-status');
        try {
          await FCAPI.post(`/admin/customers/${id}/status`, { status: nextStatus });
          FCUtils.showToast(`Customer updated to ${nextStatus}`, 'success');
          await initCustomersPage();
        } catch (err) {
          FCUtils.showToast(err.message || 'Update failed', 'danger');
        }
        return;
      }

      const verTech = event.target.closest('button[data-verify-tech]');
      if (verTech) {
        const id = verTech.getAttribute('data-verify-tech');
        try {
          await FixConnectApi.admin.verifyTechnician(id, true, 'Admin KYC verified');
          FCUtils.showToast('Technician verified and activated', 'success');
          await initTechniciansPage();
        } catch (err) {
          FCUtils.showToast(err.message || 'Verification failed', 'danger');
        }
        return;
      }

      const stTech = event.target.closest('button[data-tech-status]');
      if (stTech) {
        const id = stTech.getAttribute('data-tech-status');
        const status = stTech.getAttribute('data-status');
        try {
          await FixConnectApi.admin.setTechnicianStatus(id, status);
          FCUtils.showToast(`Technician status set to ${status}`, 'success');
          await initTechniciansPage();
        } catch (err) {
          FCUtils.showToast(err.message || 'Status update failed', 'danger');
        }
        return;
      }

      const relBtn = event.target.closest('button[data-rel-tech]');
      if (relBtn) {
        const id = relBtn.getAttribute('data-rel-tech');
        const action = relBtn.getAttribute('data-rel-action');
        try {
          await FCAPI.post(`/admin/technicians/${id}/reliability`, { action, penalty_points: 5 });
          FCUtils.showToast(`Applied ${action} enforcement`, 'success');
          await initReliabilityPage();
        } catch (err) {
          FCUtils.showToast(err.message || 'Action failed', 'danger');
        }
        return;
      }

      const reassignBtn = event.target.closest('button[data-reassign-booking]');
      if (reassignBtn) {
        activeReassignBookingId = reassignBtn.getAttribute('data-reassign-booking');
        const refEl = document.getElementById('reassignBookingRef');
        if (refEl) refEl.textContent = activeReassignBookingId;
        FCUtils.openModal('reassignBookingModal');
        return;
      }

      const cancelBk = event.target.closest('button[data-cancel-booking]');
      if (cancelBk) {
        const id = cancelBk.getAttribute('data-cancel-booking');
        try {
          await FCAPI.post(`/admin/bookings/${id}/cancel`, { reason: 'Admin master ledger cancellation' });
          FCUtils.showToast(`Cancelled booking ${id}`, 'warning');
          await loadAdminBookings();
        } catch (err) {
          FCUtils.showToast(err.message || 'Cancel failed', 'danger');
        }
        return;
      }

      const delKb = event.target.closest('button[data-delete-kb]');
      if (delKb) {
        const id = delKb.getAttribute('data-delete-kb');
        try {
          await FCAPI.delete(`/admin/knowledge-base/problems/${id}`);
          FCUtils.showToast('Knowledge base rule removed', 'info');
          await initKnowledgeBasePage();
        } catch (err) {
          FCUtils.showToast(err.message || 'Delete failed', 'danger');
        }
      }
    });

    document.getElementById('custSearchInput')?.addEventListener('input', applyCustomerFilters);
    document.getElementById('custStatusFilter')?.addEventListener('change', applyCustomerFilters);
    document.getElementById('tSearch')?.addEventListener('input', (e) => {
      const q = (e.target.value || '').trim().toLowerCase();
      renderTechnicians(
        cachedTechnicians.filter((t) => `${t.name} ${t.specialty} ${t.base_area}`.toLowerCase().includes(q))
      );
    });
    document.getElementById('bSearch')?.addEventListener('input', loadAdminBookings);
    document.getElementById('bStatusFilter')?.addEventListener('change', loadAdminBookings);
    document.getElementById('bPayFilter')?.addEventListener('change', loadAdminBookings);
    document.getElementById('bResetBtn')?.addEventListener('click', () => {
      document.getElementById('bSearch').value = '';
      document.getElementById('bStatusFilter').value = 'all';
      document.getElementById('bPayFilter').value = 'all';
      loadAdminBookings();
    });

    document.getElementById('reassignBookingForm')?.addEventListener('submit', async (event) => {
      event.preventDefault();
      if (!activeReassignBookingId) return;
      const techId = Number(document.getElementById('reassignTechSelect')?.value || 0);
      const reason = document.getElementById('reassignReasonInput')?.value.trim() || 'Admin dispatch optimization';
      try {
        await FCAPI.post(`/admin/bookings/${activeReassignBookingId}/reassign`, { technician_id: techId, reason });
        FCUtils.closeModal('reassignBookingModal');
        FCUtils.showToast(`Reassigned ${activeReassignBookingId}`, 'success');
        await loadAdminBookings();
      } catch (err) {
        FCUtils.showToast(err.message || 'Reassignment failed', 'danger');
      }
    });

    document.getElementById('addTaxonomyForm')?.addEventListener('submit', async (event) => {
      event.preventDefault();
      const payload = {
        category_name: document.getElementById('newDeviceCat')?.value || 'Washing Machine',
        symptom: document.getElementById('newProblemName')?.value.trim() || '',
        possible_causes: document.getElementById('newCauses')?.value.trim() || '',
        basic_checks: document.getElementById('newChecks')?.value.trim() || '',
        severity: (document.getElementById('newSeverity')?.value || 'MEDIUM').toUpperCase(),
      };
      try {
        await FCAPI.post('/admin/knowledge-base/problems', payload);
        FCUtils.closeModal('addTaxonomyModal');
        event.target.reset();
        FCUtils.showToast('Symptom rule saved to database', 'success');
        await initKnowledgeBasePage();
      } catch (err) {
        FCUtils.showToast(err.message || 'Unable to save rule', 'danger');
      }
    });

    document.getElementById('saveSettingsBtn')?.addEventListener('click', savePlatformSettings);
    document.getElementById('saveSettingsBtnTop')?.addEventListener('click', savePlatformSettings);

    initAdminDashboard();
    initCustomersPage();
    initTechniciansPage();
    initBookingsPage();
    initKnowledgeBasePage();
    initReliabilityPage();
    initSettingsPage();
  });
})();
