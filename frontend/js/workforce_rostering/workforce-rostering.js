(function () {
  const token = sessionStorage.getItem('fixconnect_access_token') || '';
  const mode = document.body?.dataset?.wfMode || 'technician';

  let currentTechId = null;

  function escapeHtml(value) {
    return String(value ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function showAlert(message, isError = false) {
    const box = document.getElementById('wfAlert');
    if (!box) return;
    box.textContent = message;
    box.className = isError ? 'fc-alert fc-alert-error' : 'fc-alert fc-alert-success';
    box.style.display = 'block';
  }

  async function apiRequest(url, options = {}) {
    const headers = {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    };
    const response = await fetch(url, { ...options, headers });
    const body = await response.json().catch(() => ({}));
    if (!response.ok || body.success === false) {
      throw new Error(body.message || `Request failed (${response.status})`);
    }
    return body.data;
  }

  function renderHolidays(holidays) {
    const tbody = document.getElementById('wfHolidayList');
    if (!tbody) return;
    tbody.innerHTML = holidays.length
      ? holidays
          .map(
            (h) => `
        <tr>
          <td>${escapeHtml(h.date)}</td>
          <td>${escapeHtml(h.name)}</td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="2">No AP holidays loaded.</td></tr>';
  }

  function populateTechSelect(selectId, technicians, excludeId = null) {
    const select = document.getElementById(selectId);
    if (!select) return;
    const filtered = technicians.filter((t) => excludeId === null || t.id !== excludeId);
    select.innerHTML = filtered.length
      ? filtered
          .map(
            (t) =>
              `<option value="${escapeHtml(t.id)}">#${escapeHtml(t.id)} ${escapeHtml(t.name)} (${escapeHtml(t.base_area)})</option>`
          )
          .join('')
      : '<option value="">No active technicians available</option>';
  }

  /* ----------------------------------------------------------------------
   * Technician Portal Logic
   * ---------------------------------------------------------------------- */
  function renderTechBalance(balance) {
    const el = document.getElementById('wfBalanceSummary');
    if (!el || !balance) return;
    currentTechId = balance.technician_id;
    el.textContent =
      `Available Comp-Off: ${balance.available_comp_off} day(s) | ` +
      `Earned Approved: ${balance.earned_approved} | Redeemed: ${balance.redeemed_approved} | ` +
      `Casual Used: ${balance.casual_leave_used} | Sick Used: ${balance.sick_leave_used}`;
  }

  function renderTechShifts(shifts) {
    const tbody = document.getElementById('techShiftsBody');
    const swapSelect = document.getElementById('swapShiftSelect');
    if (tbody) {
      tbody.innerHTML = shifts.length
        ? shifts
            .map((s) => {
              let actionHtml = '-';
              if (s.status === 'SCHEDULED') {
                actionHtml = `<button type="button" class="fc-btn fc-btn-sm" data-checkin-id="${escapeHtml(s.id)}">Check In</button>`;
              } else if (s.status === 'CHECKED_IN') {
                actionHtml = `<button type="button" class="fc-btn fc-btn-sm" data-complete-id="${escapeHtml(s.id)}">Complete</button>`;
              }
              const holidayBadge = s.is_holiday_shift
                ? `Holiday (${escapeHtml(s.holiday_name || 'Sunday')})`
                : 'Standard';
              return `
          <tr>
            <td>${escapeHtml(s.shift_ref)}</td>
            <td>${escapeHtml(s.shift_date)}</td>
            <td>${escapeHtml(s.slot)}</td>
            <td>${escapeHtml(s.zone_code)}</td>
            <td>${holidayBadge} - ${escapeHtml(s.overtime_multiplier)}x</td>
            <td><span class="fc-badge">${escapeHtml(s.status)}</span></td>
            <td>${actionHtml}</td>
          </tr>`;
            })
            .join('')
        : '<tr><td colspan="7">No shifts assigned yet.</td></tr>';
    }

    if (swapSelect) {
      const swappable = shifts.filter((s) => s.status === 'SCHEDULED');
      swapSelect.innerHTML = swappable.length
        ? swappable
            .map(
              (s) =>
                `<option value="${escapeHtml(s.id)}">${escapeHtml(s.shift_ref)} (${escapeHtml(s.shift_date)} ${escapeHtml(s.slot)} - ${escapeHtml(s.zone_code)})</option>`
            )
            .join('')
        : '<option value="">No SCHEDULED shifts eligible for swap</option>';
    }
  }

  function renderTechLeave(requests) {
    const tbody = document.getElementById('techLeaveBody');
    if (!tbody) return;
    tbody.innerHTML = requests.length
      ? requests
          .map(
            (r) => `
        <tr>
          <td>${escapeHtml(r.request_ref)}</td>
          <td>${escapeHtml(r.request_type)}</td>
          <td>${escapeHtml(r.start_date)} to ${escapeHtml(r.end_date)}</td>
          <td>${escapeHtml(r.hours_or_days)}</td>
          <td><span class="fc-badge">${escapeHtml(r.status)}</span></td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="5">No leave or comp-off requests submitted.</td></tr>';
  }

  function renderTechSwaps(swaps) {
    const tbody = document.getElementById('techSwapsBody');
    if (!tbody) return;
    tbody.innerHTML = swaps.length
      ? swaps
          .map((sw) => {
            const isIncoming = currentTechId !== null && sw.target_tech_id === currentTechId;
            const peerLabel = isIncoming
              ? `From #${escapeHtml(sw.requesting_tech_id)}`
              : `To #${escapeHtml(sw.target_tech_id)}`;
            const actionHtml =
              isIncoming && sw.status === 'PENDING_PEER'
                ? `<button type="button" class="fc-btn fc-btn-sm" data-peer-accept="${escapeHtml(sw.id)}">Accept</button>
                   <button type="button" class="fc-btn fc-btn-sm fc-btn-danger" data-peer-decline="${escapeHtml(sw.id)}">Decline</button>`
                : escapeHtml(sw.resolved_at ? 'Resolved' : 'Waiting');
            return `
        <tr>
          <td>${escapeHtml(sw.swap_ref)}</td>
          <td>${escapeHtml(sw.shift_ref || `#${sw.shift_id}`)} (${escapeHtml(sw.shift_date || '-')})</td>
          <td>${peerLabel}</td>
          <td><span class="fc-badge">${escapeHtml(sw.status)}</span></td>
          <td>${actionHtml}</td>
        </tr>`;
          })
          .join('')
      : '<tr><td colspan="5">No shift swap activity.</td></tr>';
  }

  async function refreshTechnicianPortal() {
    try {
      const [balance, shiftsData, leaveData, swapsData, techsData, holidaysData] = await Promise.all([
        apiRequest('/api/workforce-rostering/leave/balance'),
        apiRequest('/api/workforce-rostering/shifts'),
        apiRequest('/api/workforce-rostering/leave'),
        apiRequest('/api/workforce-rostering/swaps'),
        apiRequest('/api/workforce-rostering/technicians'),
        apiRequest('/api/workforce-rostering/holidays'),
      ]);
      renderTechBalance(balance);
      renderTechShifts(shiftsData.shifts || []);
      renderTechLeave(leaveData.leave_requests || []);
      renderTechSwaps(swapsData.swaps || []);
      populateTechSelect('swapTargetTechSelect', techsData.technicians || [], currentTechId);
      renderHolidays(holidaysData.holidays || []);
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  /* ----------------------------------------------------------------------
   * Admin Governance Console Logic
   * ---------------------------------------------------------------------- */
  function renderCoverage(report) {
    const summary = document.getElementById('coverageSummary');
    const tbody = document.getElementById('coverageMatrixBody');
    if (summary && report) {
      const holidayText = report.is_ap_holiday
        ? `AP Holiday: ${report.holiday_name}`
        : report.is_sunday
          ? 'Sunday Standby Schedule'
          : 'Regular Weekday';
      summary.textContent =
        `Date: ${report.date} (${holidayText}) | Active Shifts: ${report.total_active_shifts} | ` +
        `Checked In: ${report.checked_in_shifts} | Understaffed Zones: ${
          report.understaffed_zones.length ? report.understaffed_zones.join(', ') : 'None'
        }`;
    }
    if (tbody && report?.zone_slot_matrix) {
      const entries = Object.entries(report.zone_slot_matrix);
      tbody.innerHTML = entries
        .map(
          ([zone, slots]) => `
        <tr>
          <td>${escapeHtml(zone)}</td>
          <td>${escapeHtml(slots.MORNING ?? 0)}</td>
          <td>${escapeHtml(slots.AFTERNOON ?? 0)}</td>
          <td>${escapeHtml(slots.EVENING ?? 0)}</td>
          <td>${escapeHtml(slots.EMERGENCY_STANDBY ?? 0)}</td>
        </tr>`
        )
        .join('');
    }
  }

  function renderAdminShifts(shifts) {
    const tbody = document.getElementById('adminShiftsBody');
    if (!tbody) return;
    tbody.innerHTML = shifts.length
      ? shifts
          .map(
            (s) => `
        <tr>
          <td>${escapeHtml(s.shift_ref)}</td>
          <td>#${escapeHtml(s.technician_id)} ${escapeHtml(s.technician_name || '')}</td>
          <td>${escapeHtml(s.shift_date)}</td>
          <td>${escapeHtml(s.slot)}</td>
          <td>${escapeHtml(s.zone_code)}</td>
          <td>${escapeHtml(s.overtime_multiplier)}x${s.is_holiday_shift ? ' (Holiday)' : ''}</td>
          <td><span class="fc-badge">${escapeHtml(s.status)}</span></td>
          <td>
            ${
              s.status === 'SCHEDULED' || s.status === 'SWAP_PENDING'
                ? `<button type="button" class="fc-btn fc-btn-sm fc-btn-danger" data-cancel-shift="${escapeHtml(s.id)}">Cancel</button>`
                : '-'
            }
          </td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="8">No shifts scheduled.</td></tr>';
  }

  function renderAdminLeave(requests) {
    const tbody = document.getElementById('adminLeaveBody');
    if (!tbody) return;
    tbody.innerHTML = requests.length
      ? requests
          .map(
            (r) => `
        <tr>
          <td>${escapeHtml(r.request_ref)}</td>
          <td>#${escapeHtml(r.technician_id)} ${escapeHtml(r.technician_name || '')}</td>
          <td>${escapeHtml(r.request_type)}</td>
          <td>${escapeHtml(r.start_date)} to ${escapeHtml(r.end_date)}</td>
          <td>${escapeHtml(r.hours_or_days)}</td>
          <td><span class="fc-badge">${escapeHtml(r.status)}</span></td>
          <td>
            ${
              r.status === 'PENDING'
                ? `<button type="button" class="fc-btn fc-btn-sm" data-leave-approve="${escapeHtml(r.id)}">Approve</button>
                   <button type="button" class="fc-btn fc-btn-sm fc-btn-danger" data-leave-reject="${escapeHtml(r.id)}">Reject</button>`
                : '-'
            }
          </td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="7">No leave requests recorded.</td></tr>';
  }

  function renderAdminSwaps(swaps) {
    const tbody = document.getElementById('adminSwapsBody');
    if (!tbody) return;
    tbody.innerHTML = swaps.length
      ? swaps
          .map(
            (sw) => `
        <tr>
          <td>${escapeHtml(sw.swap_ref)}</td>
          <td>${escapeHtml(sw.shift_ref || `#${sw.shift_id}`)} (${escapeHtml(sw.shift_date || '-')})</td>
          <td>#${escapeHtml(sw.requesting_tech_id)} -&gt; #${escapeHtml(sw.target_tech_id)}</td>
          <td><span class="fc-badge">${escapeHtml(sw.status)}</span></td>
          <td>
            ${
              sw.status === 'PENDING_ADMIN'
                ? `<button type="button" class="fc-btn fc-btn-sm" data-swap-approve="${escapeHtml(sw.id)}">Approve</button>
                   <button type="button" class="fc-btn fc-btn-sm fc-btn-danger" data-swap-reject="${escapeHtml(sw.id)}">Reject</button>`
                : sw.status === 'PENDING_PEER'
                  ? `<button type="button" class="fc-btn fc-btn-sm fc-btn-danger" data-swap-reject="${escapeHtml(sw.id)}">Reject</button>`
                  : '-'
            }
          </td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="5">No shift swap requests found.</td></tr>';
  }

  async function refreshAdminConsole() {
    try {
      const covDateEl = document.getElementById('coverageDateInput');
      const covDate = covDateEl?.value || new Date().toISOString().slice(0, 10);
      if (covDateEl && !covDateEl.value) covDateEl.value = covDate;

      const [coverage, shiftsData, leaveData, swapsData, techsData, holidaysData] = await Promise.all([
        apiRequest(`/api/workforce-rostering/coverage?date=${encodeURIComponent(covDate)}`),
        apiRequest('/api/workforce-rostering/shifts'),
        apiRequest('/api/workforce-rostering/leave'),
        apiRequest('/api/workforce-rostering/swaps'),
        apiRequest('/api/workforce-rostering/technicians'),
        apiRequest('/api/workforce-rostering/holidays'),
      ]);
      renderCoverage(coverage);
      renderAdminShifts(shiftsData.shifts || []);
      renderAdminLeave(leaveData.leave_requests || []);
      renderAdminSwaps(swapsData.swaps || []);
      populateTechSelect('shiftTechSelect', techsData.technicians || []);
      renderHolidays(holidaysData.holidays || []);
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  function bindTechnicianEvents() {
    document.getElementById('techShiftsBody')?.addEventListener('click', async (evt) => {
      const checkInBtn = evt.target.closest('button[data-checkin-id]');
      const completeBtn = evt.target.closest('button[data-complete-id]');
      try {
        if (checkInBtn) {
          const updated = await apiRequest(`/api/workforce-rostering/shifts/${checkInBtn.dataset.checkinId}/check-in`, {
            method: 'POST',
          });
          showAlert(`Checked into ${updated.shift_ref}.`);
          await refreshTechnicianPortal();
        } else if (completeBtn) {
          const updated = await apiRequest(`/api/workforce-rostering/shifts/${completeBtn.dataset.completeId}/complete`, {
            method: 'POST',
          });
          showAlert(`Completed shift ${updated.shift_ref}.`);
          await refreshTechnicianPortal();
        }
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('leaveRequestForm')?.addEventListener('submit', async (evt) => {
      evt.preventDefault();
      try {
        const created = await apiRequest('/api/workforce-rostering/leave', {
          method: 'POST',
          body: JSON.stringify({
            request_type: document.getElementById('leaveType').value,
            start_date: document.getElementById('leaveStartDate').value,
            end_date: document.getElementById('leaveEndDate').value,
            hours_or_days: Number(document.getElementById('leaveUnits').value),
            reason: document.getElementById('leaveReason').value,
          }),
        });
        showAlert(`Submitted ${created.request_ref} (${created.status}).`);
        evt.target.reset();
        await refreshTechnicianPortal();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('swapOfferForm')?.addEventListener('submit', async (evt) => {
      evt.preventDefault();
      try {
        const created = await apiRequest('/api/workforce-rostering/swaps', {
          method: 'POST',
          body: JSON.stringify({
            shift_id: Number(document.getElementById('swapShiftSelect').value),
            target_tech_id: Number(document.getElementById('swapTargetTechSelect').value),
            reason: document.getElementById('swapReasonInput').value,
          }),
        });
        showAlert(`Sent swap offer ${created.swap_ref} (${created.status}).`);
        evt.target.reset();
        await refreshTechnicianPortal();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('techSwapsBody')?.addEventListener('click', async (evt) => {
      const acceptBtn = evt.target.closest('button[data-peer-accept]');
      const declineBtn = evt.target.closest('button[data-peer-decline]');
      try {
        if (acceptBtn) {
          const updated = await apiRequest(`/api/workforce-rostering/swaps/${acceptBtn.dataset.peerAccept}/peer-respond`, {
            method: 'POST',
            body: JSON.stringify({ decision: 'ACCEPT' }),
          });
          showAlert(`Accepted swap ${updated.swap_ref}; awaiting Admin approval.`);
          await refreshTechnicianPortal();
        } else if (declineBtn) {
          const updated = await apiRequest(`/api/workforce-rostering/swaps/${declineBtn.dataset.peerDecline}/peer-respond`, {
            method: 'POST',
            body: JSON.stringify({ decision: 'DECLINE' }),
          });
          showAlert(`Declined swap ${updated.swap_ref}.`);
          await refreshTechnicianPortal();
        }
      } catch (err) {
        showAlert(err.message, true);
      }
    });
  }

  function bindAdminEvents() {
    document.getElementById('coverageRefreshBtn')?.addEventListener('click', refreshAdminConsole);

    document.getElementById('createShiftForm')?.addEventListener('submit', async (evt) => {
      evt.preventDefault();
      try {
        const created = await apiRequest('/api/workforce-rostering/shifts', {
          method: 'POST',
          body: JSON.stringify({
            technician_id: Number(document.getElementById('shiftTechSelect').value),
            shift_date: document.getElementById('shiftDateInput').value,
            slot: document.getElementById('shiftSlotSelect').value,
            zone_code: document.getElementById('shiftZoneSelect').value,
          }),
        });
        showAlert(`Scheduled ${created.shift_ref} (${created.overtime_multiplier}x OT).`);
        await refreshAdminConsole();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('adminShiftsBody')?.addEventListener('click', async (evt) => {
      const btn = evt.target.closest('button[data-cancel-shift]');
      if (!btn) return;
      try {
        const updated = await apiRequest(`/api/workforce-rostering/shifts/${btn.dataset.cancelShift}/cancel`, {
          method: 'POST',
        });
        showAlert(`Cancelled shift ${updated.shift_ref}.`);
        await refreshAdminConsole();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('adminLeaveBody')?.addEventListener('click', async (evt) => {
      const approveBtn = evt.target.closest('button[data-leave-approve]');
      const rejectBtn = evt.target.closest('button[data-leave-reject]');
      if (!approveBtn && !rejectBtn) return;
      const id = approveBtn ? approveBtn.dataset.leaveApprove : rejectBtn.dataset.leaveReject;
      const decision = approveBtn ? 'APPROVE' : 'REJECT';
      try {
        const updated = await apiRequest(`/api/workforce-rostering/leave/${id}/review`, {
          method: 'POST',
          body: JSON.stringify({ decision }),
        });
        showAlert(`Leave request ${updated.request_ref} ${updated.status}.`);
        await refreshAdminConsole();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('adminSwapsBody')?.addEventListener('click', async (evt) => {
      const approveBtn = evt.target.closest('button[data-swap-approve]');
      const rejectBtn = evt.target.closest('button[data-swap-reject]');
      if (!approveBtn && !rejectBtn) return;
      const id = approveBtn ? approveBtn.dataset.swapApprove : rejectBtn.dataset.swapReject;
      const decision = approveBtn ? 'APPROVE' : 'REJECT';
      try {
        const updated = await apiRequest(`/api/workforce-rostering/swaps/${id}/admin-review`, {
          method: 'POST',
          body: JSON.stringify({ decision }),
        });
        showAlert(`Swap ${updated.swap_ref} ${updated.status}.`);
        await refreshAdminConsole();
      } catch (err) {
        showAlert(err.message, true);
      }
    });
  }

  function init() {
    if (mode === 'admin') {
      bindAdminEvents();
      refreshAdminConsole();
    } else {
      bindTechnicianEvents();
      refreshTechnicianPortal();
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
