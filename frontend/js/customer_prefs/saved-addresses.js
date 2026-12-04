/**
 * FIXCONNECT - Customer Saved Addresses, Delegates & Booking Templates Controller
 */

(function () {
  'use strict';

  const API_ROOT = '/api/customer-prefs';

  const state = {
    user: null,
    addresses: [],
    delegates: [],
    delegateMeta: { active_count: 0, max_delegates: 5, remaining_slots: 5 },
    templates: [],
    prefill: null,
  };

  function escapeHtml(value) {
    if (value === null || value === undefined) return '';
    return String(value)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function showToast(message, type = 'info') {
    if (typeof window.FCUtils !== 'undefined' && typeof window.FCUtils.showToast === 'function') {
      window.FCUtils.showToast(escapeHtml(message), type);
      return;
    }
    window.alert(message);
  }

  function getAuthHeaders(extra = {}) {
    const token =
      typeof sessionStorage !== 'undefined'
        ? sessionStorage.getItem('fixconnect_access_token')
        : null;
    return {
      'Content-Type': 'application/json',
      Accept: 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...extra,
    };
  }

  async function apiRequest(path, options = {}) {
    const response = await fetch(path, {
      ...options,
      credentials: 'include',
      headers: getAuthHeaders(options.headers || {}),
    });
    const body = await response.json().catch(() => ({}));
    if (!response.ok || body.success === false) {
      const err = new Error(body.message || `Request failed (${response.status})`);
      err.status = response.status;
      err.body = body;
      throw err;
    }
    return body;
  }

  function formatZoneBadge(zone) {
    const map = {
      VIJAYAWADA_CORE: { cls: 'bg-success-subtle text-success border border-success-subtle', label: 'Vijayawada Core' },
      VIJAYAWADA_PERI_URBAN: { cls: 'bg-info-subtle text-info border border-info-subtle', label: 'Vijayawada Peri-Urban' },
      EXTERNAL_SERVICE_ZONE: { cls: 'bg-warning-subtle text-dark border border-warning-subtle', label: 'External Service Zone' },
    };
    const meta = map[zone] || { cls: 'bg-secondary-subtle text-secondary', label: zone || 'Unknown' };
    return `<span class="badge ${meta.cls}">${escapeHtml(meta.label)}</span>`;
  }

  async function verifySession() {
    try {
      const res = await apiRequest('/api/auth/me', { method: 'GET' });
      const user = res && res.data ? (res.data.user || res.data) : null;
      if (!user || !['CUSTOMER', 'ADMIN'].includes(user.role)) {
        window.location.href = '../login.html';
        return null;
      }
      state.user = user;
      const name = user.name || user.email || 'Customer';
      const avatar = name
        .split(/\s+/)
        .map((p) => p[0] || '')
        .join('')
        .slice(0, 2)
        .toUpperCase() || 'CU';
      const avatarEl = document.getElementById('sideUserAvatar');
      const nameEl = document.getElementById('sideUserName');
      if (avatarEl) avatarEl.textContent = avatar;
      if (nameEl) nameEl.textContent = name;
      return user;
    } catch (err) {
      if (err.status === 401 || err.status === 403) {
        window.location.href = '../login.html';
        return null;
      }
      showToast(err.message || 'Unable to verify session', 'danger');
      return null;
    }
  }

  async function loadAllData() {
    const zoneFilter = document.getElementById('zoneFilterSelect')?.value || '';
    const addrQuery = zoneFilter ? `?zone=${encodeURIComponent(zoneFilter)}` : '';

    const [addrRes, delRes, tplRes, prefillRes] = await Promise.all([
      apiRequest(`${API_ROOT}/addresses${addrQuery}`, { method: 'GET' }),
      apiRequest(`${API_ROOT}/delegates`, { method: 'GET' }),
      apiRequest(`${API_ROOT}/templates`, { method: 'GET' }),
      apiRequest(`${API_ROOT}/prefill-summary`, { method: 'GET' }),
    ]);

    state.addresses = addrRes.data?.addresses || [];
    state.delegates = delRes.data?.delegates || [];
    state.delegateMeta = {
      active_count: delRes.data?.active_count ?? state.delegates.length,
      max_delegates: delRes.data?.max_delegates ?? 5,
      remaining_slots: delRes.data?.remaining_slots ?? Math.max(0, 5 - state.delegates.length),
    };
    state.templates = tplRes.data?.templates || [];
    state.prefill = prefillRes.data || null;

    renderKpis();
    renderAddresses();
    renderDelegates();
    renderTemplateAddressDropdown();
    renderTemplates();
    renderPrefillSummary();
  }

  function renderKpis() {
    const counts = state.prefill?.counts || {};
    const defAddr = state.prefill?.default_address;
    const zoneCov = state.prefill?.zone_coverage;

    document.getElementById('kpiAddressCount').textContent = String(counts.active_addresses ?? state.addresses.length);
    document.getElementById('kpiDefaultLabel').textContent = defAddr
      ? `Default: ${defAddr.label} (${defAddr.pincode})`
      : 'No default set';

    document.getElementById('kpiDefaultZone').textContent = defAddr ? defAddr.municipal_zone : '--';
    document.getElementById('kpiDefaultSla').textContent = zoneCov
      ? `Dispatch SLA ~${zoneCov.dispatch_sla_minutes} mins`
      : 'Add an address to classify';

    document.getElementById('kpiDelegateCount').textContent = `${state.delegateMeta.active_count} / ${state.delegateMeta.max_delegates}`;
    document.getElementById('kpiDelegateSlots').textContent = `${state.delegateMeta.remaining_slots} slots available`;
    document.getElementById('delegateSlotBadge').textContent = `${state.delegateMeta.active_count} / ${state.delegateMeta.max_delegates} used`;

    document.getElementById('kpiTemplateCount').textContent = String(counts.templates ?? state.templates.length);

    const sideZoneEl = document.getElementById('sideUserZone');
    if (sideZoneEl && zoneCov) {
      sideZoneEl.textContent = zoneCov.label;
    }
  }

  function renderAddresses() {
    const container = document.getElementById('addressesListContainer');
    if (!container) return;

    if (!state.addresses.length) {
      container.innerHTML = '<div class="text-muted small py-4 text-center">No saved addresses found. Add your first doorstep service address on the left.</div>';
      return;
    }

    container.innerHTML = state.addresses
      .map((a) => {
        const defaultBadge = a.is_default
          ? '<span class="badge bg-primary text-white">Default</span>'
          : '';
        return `
          <div class="border rounded-3 p-3 bg-white">
            <div class="d-flex flex-wrap justify-content-between align-items-start gap-2 mb-2">
              <div class="d-flex flex-wrap align-items-center gap-2">
                <span class="badge bg-dark-subtle text-dark">${escapeHtml(a.label)}</span>
                ${defaultBadge}
                ${formatZoneBadge(a.municipal_zone)}
                <span class="font-monospace small text-muted">${escapeHtml(a.address_ref)}</span>
              </div>
              <div class="d-flex gap-1">
                ${!a.is_default ? `<button type="button" class="btn btn-sm btn-outline-primary" data-action="set-default-addr" data-id="${a.id}">Set Default</button>` : ''}
                <button type="button" class="btn btn-sm btn-outline-secondary" data-action="edit-addr" data-id="${a.id}">Edit</button>
                <button type="button" class="btn btn-sm btn-outline-danger" data-action="delete-addr" data-id="${a.id}">Remove</button>
              </div>
            </div>
            <div class="fw-semibold text-dark">${escapeHtml(a.recipient_name)} &bull; <span class="font-monospace">${escapeHtml(a.contact_phone)}</span></div>
            <div class="small text-secondary mt-1">${escapeHtml(a.street_line)}${a.landmark ? `, ${escapeHtml(a.landmark)}` : ''}</div>
            <div class="small text-muted mt-1">${escapeHtml(a.city)} - <strong class="font-monospace">${escapeHtml(a.pincode)}</strong>${a.floor_and_lift_info ? ` &bull; ${escapeHtml(a.floor_and_lift_info)}` : ''}</div>
          </div>
        `;
      })
      .join('');
  }

  function renderDelegates() {
    const container = document.getElementById('delegatesListContainer');
    if (!container) return;

    if (!state.delegates.length) {
      container.innerHTML = '<div class="text-muted small py-4 text-center">No household delegates configured yet.</div>';
      return;
    }

    container.innerHTML = state.delegates
      .map((d) => {
        const otpBadge = d.verified_otp_flag
          ? '<span class="badge bg-success-subtle text-success">OTP Verified</span>'
          : '<span class="badge bg-warning-subtle text-dark">OTP Pending</span>';
        const emergencyBadge = d.emergency_contact
          ? '<span class="badge bg-danger-subtle text-danger">Emergency Contact</span>'
          : '';
        const approvalInfo = d.can_approve_estimates
          ? `<span class="badge bg-primary-subtle text-primary">Estimate Cap: &#8377;${escapeHtml(Number(d.max_approval_limit_inr || 0).toLocaleString('en-IN'))}</span>`
          : '<span class="badge bg-secondary-subtle text-secondary">View / Handover Only</span>';

        return `
          <div class="border rounded-3 p-3 bg-white">
            <div class="d-flex flex-wrap justify-content-between align-items-start gap-2 mb-2">
              <div>
                <div class="fw-bold text-dark">${escapeHtml(d.full_name)} <span class="badge bg-light text-dark border ms-1">${escapeHtml(d.relationship)}</span></div>
                <div class="small text-muted font-monospace">${escapeHtml(d.phone)} &bull; ${escapeHtml(d.delegate_ref)}</div>
              </div>
              <div class="d-flex flex-wrap gap-1">
                ${!d.verified_otp_flag ? `<button type="button" class="btn btn-sm btn-outline-success" data-action="verify-del-otp" data-id="${d.id}">Verify OTP</button>` : ''}
                ${d.can_approve_estimates ? `<button type="button" class="btn btn-sm btn-outline-primary" data-action="check-del-cap" data-id="${d.id}">Test Cap</button>` : ''}
                <button type="button" class="btn btn-sm btn-outline-secondary" data-action="edit-del" data-id="${d.id}">Edit</button>
                <button type="button" class="btn btn-sm btn-outline-danger" data-action="delete-del" data-id="${d.id}">Remove</button>
              </div>
            </div>
            <div class="d-flex flex-wrap gap-2 mt-2">
              ${otpBadge}
              ${approvalInfo}
              ${emergencyBadge}
            </div>
          </div>
        `;
      })
      .join('');
  }

  function renderTemplateAddressDropdown() {
    const select = document.getElementById('tplAddressId');
    if (!select) return;
    const prev = select.value;
    const options = ['<option value="">Auto-use default address</option>'];
    state.addresses.forEach((a) => {
      options.push(
        `<option value="${a.id}">${escapeHtml(a.label)} - ${escapeHtml(a.street_line)} (${escapeHtml(a.pincode)})</option>`
      );
    });
    select.innerHTML = options.join('');
    if (prev && state.addresses.some((a) => String(a.id) === String(prev))) {
      select.value = prev;
    }
  }

  function renderTemplates() {
    const container = document.getElementById('templatesListContainer');
    if (!container) return;

    if (!state.templates.length) {
      container.innerHTML = '<div class="text-muted small py-4 text-center">No booking templates saved yet.</div>';
      return;
    }

    container.innerHTML = state.templates
      .map((t) => {
        const addrLabel = t.address
          ? `${escapeHtml(t.address.label)} (${escapeHtml(t.address.pincode)})`
          : 'Default Address Fallback';
        return `
          <div class="border rounded-3 p-3 bg-white">
            <div class="d-flex flex-wrap justify-content-between align-items-start gap-2 mb-2">
              <div>
                <div class="fw-bold text-dark">${escapeHtml(t.template_name)}</div>
                <div class="small text-muted font-monospace">${escapeHtml(t.template_ref)}</div>
              </div>
              <div class="d-flex gap-1">
                <button type="button" class="btn btn-sm btn-outline-secondary" data-action="edit-tpl" data-id="${t.id}">Edit</button>
                <button type="button" class="btn btn-sm btn-outline-danger" data-action="delete-tpl" data-id="${t.id}">Delete</button>
              </div>
            </div>
            <div class="d-flex flex-wrap gap-2 small mb-2">
              <span class="badge bg-primary-subtle text-primary">${escapeHtml(t.appliance_category)}</span>
              <span class="badge bg-info-subtle text-info">${escapeHtml(t.preferred_slot)}</span>
              <span class="badge bg-light text-dark border">Lang: ${escapeHtml(t.preferred_language)}</span>
              <span class="badge bg-light text-dark border">${addrLabel}</span>
              ${t.call_before_arrival ? '<span class="badge bg-success-subtle text-success">Call Before Arrival</span>' : ''}
            </div>
            ${t.special_instructions ? `<div class="small text-secondary fst-italic">"${escapeHtml(t.special_instructions)}"</div>` : ''}
          </div>
        `;
      })
      .join('');
  }

  function renderPrefillSummary() {
    const container = document.getElementById('prefillSummaryContainer');
    if (!container || !state.prefill) return;
    const resolved = state.prefill.resolved_booking_address;
    const zone = state.prefill.zone_coverage;
    const tpl = state.prefill.selected_template;
    const emergency = state.prefill.emergency_contacts || [];

    container.innerHTML = `
      <div class="mb-1"><strong>Resolved Doorstep Address:</strong> ${resolved ? `${escapeHtml(resolved.label)} - ${escapeHtml(resolved.street_line)} (${escapeHtml(resolved.pincode)})` : 'None'}</div>
      <div class="mb-1"><strong>Municipal Coverage:</strong> ${zone ? `${escapeHtml(zone.label)} (~${escapeHtml(zone.dispatch_sla_minutes)} mins)` : 'N/A'}</div>
      <div class="mb-1"><strong>Latest Template:</strong> ${tpl ? `${escapeHtml(tpl.template_name)} (${escapeHtml(tpl.appliance_category)} / ${escapeHtml(tpl.preferred_slot)})` : 'None'}</div>
      <div><strong>Emergency Contacts:</strong> ${emergency.length ? emergency.map((e) => escapeHtml(e.full_name)).join(', ') : 'None configured'}</div>
    `;
  }

  async function handlePinPreview() {
    const pin = document.getElementById('addrPincode').value.trim();
    const preview = document.getElementById('pinZonePreview');
    if (!pin) {
      preview.classList.add('d-none');
      return;
    }
    try {
      const res = await apiRequest(`${API_ROOT}/zone-check?pincode=${encodeURIComponent(pin)}`, { method: 'GET' });
      const d = res.data;
      preview.classList.remove('d-none');
      preview.innerHTML = `
        <strong>${escapeHtml(d.municipal_zone)}</strong> &mdash; ${escapeHtml(d.label)}
        (Dispatch SLA: ${escapeHtml(d.dispatch_sla_minutes)} mins). ${escapeHtml(d.coverage_note)}
      `;
    } catch (err) {
      preview.classList.remove('d-none');
      preview.innerHTML = `<span class="text-danger">${escapeHtml(err.message)}</span>`;
    }
  }

  function resetAddressForm() {
    document.getElementById('addrEditId').value = '';
    document.getElementById('addressForm').reset();
    document.getElementById('addrCity').value = 'Vijayawada';
    document.getElementById('addressFormTitle').textContent = 'Add Saved Address';
    document.getElementById('resetAddressFormBtn').classList.add('d-none');
    document.getElementById('pinZonePreview').classList.add('d-none');
  }

  function resetDelegateForm() {
    document.getElementById('delEditId').value = '';
    document.getElementById('delegateForm').reset();
    document.getElementById('delMaxLimit').value = '0.00';
    document.getElementById('delegateFormTitle').textContent = 'Add Household Delegate';
    document.getElementById('resetDelegateFormBtn').classList.add('d-none');
  }

  function resetTemplateForm() {
    document.getElementById('tplEditId').value = '';
    document.getElementById('templateForm').reset();
    document.getElementById('tplCallBefore').checked = true;
    document.getElementById('templateFormTitle').textContent = 'Create Booking Template';
    document.getElementById('resetTemplateFormBtn').classList.add('d-none');
  }

  async function handleAddressSubmit(evt) {
    evt.preventDefault();
    const editId = document.getElementById('addrEditId').value;
    const payload = {
      label: document.getElementById('addrLabel').value,
      recipient_name: document.getElementById('addrRecipient').value.trim(),
      contact_phone: document.getElementById('addrPhone').value.trim(),
      street_line: document.getElementById('addrStreet').value.trim(),
      landmark: document.getElementById('addrLandmark').value.trim() || null,
      city: document.getElementById('addrCity').value.trim(),
      pincode: document.getElementById('addrPincode').value.trim(),
      floor_and_lift_info: document.getElementById('addrFloorLift').value.trim() || null,
      is_default: document.getElementById('addrIsDefault').checked,
    };

    try {
      if (editId) {
        await apiRequest(`${API_ROOT}/addresses/${editId}`, { method: 'PUT', body: JSON.stringify(payload) });
        showToast('Saved address updated successfully.', 'success');
      } else {
        await apiRequest(`${API_ROOT}/addresses`, { method: 'POST', body: JSON.stringify(payload) });
        showToast('Saved address added successfully.', 'success');
      }
      resetAddressForm();
      await loadAllData();
    } catch (err) {
      showToast(err.message || 'Unable to save address', 'danger');
    }
  }

  async function handleDelegateSubmit(evt) {
    evt.preventDefault();
    const editId = document.getElementById('delEditId').value;
    const canApprove = document.getElementById('delCanApprove').checked;
    const payload = {
      full_name: document.getElementById('delFullName').value.trim(),
      relationship: document.getElementById('delRelationship').value,
      phone: document.getElementById('delPhone').value.trim(),
      can_approve_estimates: canApprove,
      max_approval_limit_inr: canApprove ? document.getElementById('delMaxLimit').value : '0.00',
      emergency_contact: document.getElementById('delEmergency').checked,
    };

    try {
      if (editId) {
        await apiRequest(`${API_ROOT}/delegates/${editId}`, { method: 'PUT', body: JSON.stringify(payload) });
        showToast('Household delegate updated successfully.', 'success');
      } else {
        await apiRequest(`${API_ROOT}/delegates`, { method: 'POST', body: JSON.stringify(payload) });
        showToast('Household delegate added successfully.', 'success');
      }
      resetDelegateForm();
      await loadAllData();
    } catch (err) {
      showToast(err.message || 'Unable to save delegate', 'danger');
    }
  }

  async function handleTemplateSubmit(evt) {
    evt.preventDefault();
    const editId = document.getElementById('tplEditId').value;
    const addrIdRaw = document.getElementById('tplAddressId').value;
    const payload = {
      template_name: document.getElementById('tplName').value.trim(),
      appliance_category: document.getElementById('tplCategory').value,
      preferred_slot: document.getElementById('tplSlot').value,
      address_id: addrIdRaw ? Number(addrIdRaw) : null,
      preferred_language: document.getElementById('tplLanguage').value,
      special_instructions: document.getElementById('tplInstructions').value.trim() || null,
      call_before_arrival: document.getElementById('tplCallBefore').checked,
    };

    try {
      if (editId) {
        await apiRequest(`${API_ROOT}/templates/${editId}`, { method: 'PUT', body: JSON.stringify(payload) });
        showToast('Booking template updated successfully.', 'success');
      } else {
        await apiRequest(`${API_ROOT}/templates`, { method: 'POST', body: JSON.stringify(payload) });
        showToast('Booking template created successfully.', 'success');
      }
      resetTemplateForm();
      await loadAllData();
    } catch (err) {
      showToast(err.message || 'Unable to save booking template', 'danger');
    }
  }

  async function handleContainerActions(evt) {
    const btn = evt.target.closest('button[data-action]');
    if (!btn) return;
    const action = btn.dataset.action;
    const id = Number(btn.dataset.id);

    try {
      if (action === 'set-default-addr') {
        await apiRequest(`${API_ROOT}/addresses/${id}/set-default`, { method: 'POST' });
        showToast('Default address updated.', 'success');
        await loadAllData();
      } else if (action === 'edit-addr') {
        const addr = state.addresses.find((a) => a.id === id);
        if (!addr) return;
        document.getElementById('addrEditId').value = String(addr.id);
        document.getElementById('addrLabel').value = addr.label;
        document.getElementById('addrRecipient').value = addr.recipient_name;
        document.getElementById('addrPhone').value = addr.contact_phone;
        document.getElementById('addrStreet').value = addr.street_line;
        document.getElementById('addrLandmark').value = addr.landmark || '';
        document.getElementById('addrCity').value = addr.city;
        document.getElementById('addrPincode').value = addr.pincode;
        document.getElementById('addrFloorLift').value = addr.floor_and_lift_info || '';
        document.getElementById('addrIsDefault').checked = Boolean(addr.is_default);
        document.getElementById('addressFormTitle').textContent = 'Edit Saved Address';
        document.getElementById('resetAddressFormBtn').classList.remove('d-none');
      } else if (action === 'delete-addr') {
        await apiRequest(`${API_ROOT}/addresses/${id}`, { method: 'DELETE' });
        showToast('Saved address removed.', 'info');
        await loadAllData();
      } else if (action === 'verify-del-otp') {
        const code = window.prompt('Enter 6-digit OTP shared with delegate:', '482910');
        if (!code) return;
        await apiRequest(`${API_ROOT}/delegates/${id}/verify-otp`, {
          method: 'POST',
          body: JSON.stringify({ otp_code: code.trim() }),
        });
        showToast('Delegate OTP verified.', 'success');
        await loadAllData();
      } else if (action === 'check-del-cap') {
        const amt = window.prompt('Enter sample repair estimate amount (INR) to test delegate authority:', '2500');
        if (!amt) return;
        const res = await apiRequest(`${API_ROOT}/delegates/${id}/evaluate-approval`, {
          method: 'POST',
          body: JSON.stringify({ estimate_amount_inr: amt.trim() }),
        });
        const d = res.data;
        showToast(
          d.authorized
            ? `Authorized (Remaining headroom: Rs ${d.remaining_headroom_inr})`
            : `Not authorized (${d.reason})`,
          d.authorized ? 'success' : 'warning'
        );
      } else if (action === 'edit-del') {
        const del = state.delegates.find((d) => d.id === id);
        if (!del) return;
        document.getElementById('delEditId').value = String(del.id);
        document.getElementById('delFullName').value = del.full_name;
        document.getElementById('delRelationship').value = del.relationship;
        document.getElementById('delPhone').value = del.phone;
        document.getElementById('delCanApprove').checked = Boolean(del.can_approve_estimates);
        document.getElementById('delMaxLimit').value = String(del.max_approval_limit_inr ?? 0);
        document.getElementById('delEmergency').checked = Boolean(del.emergency_contact);
        document.getElementById('delegateFormTitle').textContent = 'Edit Household Delegate';
        document.getElementById('resetDelegateFormBtn').classList.remove('d-none');
      } else if (action === 'delete-del') {
        await apiRequest(`${API_ROOT}/delegates/${id}`, { method: 'DELETE' });
        showToast('Household delegate deactivated.', 'info');
        await loadAllData();
      } else if (action === 'edit-tpl') {
        const tpl = state.templates.find((t) => t.id === id);
        if (!tpl) return;
        document.getElementById('tplEditId').value = String(tpl.id);
        document.getElementById('tplName').value = tpl.template_name;
        document.getElementById('tplCategory').value = tpl.appliance_category;
        document.getElementById('tplSlot').value = tpl.preferred_slot;
        document.getElementById('tplAddressId').value = tpl.address_id ? String(tpl.address_id) : '';
        document.getElementById('tplLanguage').value = tpl.preferred_language;
        document.getElementById('tplInstructions').value = tpl.special_instructions || '';
        document.getElementById('tplCallBefore').checked = Boolean(tpl.call_before_arrival);
        document.getElementById('templateFormTitle').textContent = 'Edit Booking Template';
        document.getElementById('resetTemplateFormBtn').classList.remove('d-none');
      } else if (action === 'delete-tpl') {
        await apiRequest(`${API_ROOT}/templates/${id}`, { method: 'DELETE' });
        showToast('Booking template deleted.', 'info');
        await loadAllData();
      }
    } catch (err) {
      showToast(err.message || 'Action failed', 'danger');
    }
  }

  async function handleLogout(evt) {
    evt.preventDefault();
    try {
      await apiRequest('/api/auth/logout', { method: 'POST' });
    } catch (_err) {
      // Ignore network errors on logout
    }
    if (typeof sessionStorage !== 'undefined') {
      sessionStorage.removeItem('fixconnect_access_token');
    }
    localStorage.removeItem('fixconnect_user');
    localStorage.removeItem('fixconnect_profile');
    window.location.href = '../login.html';
  }

  function bindEvents() {
    document.getElementById('addressForm')?.addEventListener('submit', handleAddressSubmit);
    document.getElementById('delegateForm')?.addEventListener('submit', handleDelegateSubmit);
    document.getElementById('templateForm')?.addEventListener('submit', handleTemplateSubmit);

    document.getElementById('resetAddressFormBtn')?.addEventListener('click', resetAddressForm);
    document.getElementById('resetDelegateFormBtn')?.addEventListener('click', resetDelegateForm);
    document.getElementById('resetTemplateFormBtn')?.addEventListener('click', resetTemplateForm);

    document.getElementById('checkPinBtn')?.addEventListener('click', handlePinPreview);
    document.getElementById('zoneFilterSelect')?.addEventListener('change', loadAllData);
    document.getElementById('refreshAllBtn')?.addEventListener('click', loadAllData);
    document.getElementById('logoutNavBtn')?.addEventListener('click', handleLogout);

    document.getElementById('addressesListContainer')?.addEventListener('click', handleContainerActions);
    document.getElementById('delegatesListContainer')?.addEventListener('click', handleContainerActions);
    document.getElementById('templatesListContainer')?.addEventListener('click', handleContainerActions);
  }

  async function init() {
    bindEvents();
    const user = await verifySession();
    if (!user) return;
    try {
      await loadAllData();
    } catch (err) {
      showToast(err.message || 'Failed to load preferences', 'danger');
    }
  }

  document.addEventListener('DOMContentLoaded', init);
})();
