(function () {
  const token = sessionStorage.getItem('fixconnect_access_token') || '';

  function escapeHtml(value) {
    return String(value ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function showAlert(message, isError = false) {
    const box = document.getElementById('adminAcademyAlert');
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

  async function refreshAdminAcademy() {
    try {
      const [enrollData, toolsData] = await Promise.all([
        apiRequest('/api/academy/enrollments'),
        apiRequest('/api/academy/toolkits'),
      ]);
      renderSignoffs(enrollData.enrollments || []);
      renderToolkits(toolsData.toolkits || []);
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  function renderSignoffs(enrollments) {
    const tbody = document.getElementById('adminSignoffBody');
    if (!tbody) return;
    tbody.innerHTML = enrollments.length
      ? enrollments
          .map(
            (e) => `
        <tr>
          <td>${escapeHtml(e.enrollment_ref)}</td>
          <td>#${escapeHtml(e.technician_id)}</td>
          <td>${escapeHtml(e.course_code)}</td>
          <td>${e.exam_score_pct !== null ? `${escapeHtml(e.exam_score_pct)}%` : '-'}</td>
          <td><span class="fc-badge">${escapeHtml(e.status)}</span></td>
          <td>
            ${
              e.status === 'PRACTICAL_PENDING'
                ? `<button type="button" class="fc-btn fc-btn-sm" data-signoff-id="${escapeHtml(e.id)}">Approve Lab Signoff</button>`
                : escapeHtml(e.certificate_id || '-')
            }
          </td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="6">No technician enrollments recorded.</td></tr>';
  }

  function renderToolkits(toolkits) {
    const tbody = document.getElementById('adminToolkitsBody');
    if (!tbody) return;
    tbody.innerHTML = toolkits.length
      ? toolkits
          .map(
            (t) => `
        <tr>
          <td>${escapeHtml(t.asset_tag)}</td>
          <td>${escapeHtml(t.tool_type)}</td>
          <td>${t.assigned_technician_id ? `#${escapeHtml(t.assigned_technician_id)}` : 'Unassigned'}</td>
          <td>${escapeHtml(t.next_calibration_due || '-')}</td>
          <td><span class="fc-badge">${escapeHtml(t.status)}</span></td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="5">No registered toolkits.</td></tr>';
  }

  document.getElementById('syncCurriculumBtn')?.addEventListener('click', async () => {
    try {
      const data = await apiRequest('/api/academy/courses/sync', { method: 'POST' });
      showAlert(`Synced ${data.count} canonical curriculum courses.`);
      await refreshAdminAcademy();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  document.getElementById('lockoutSweepBtn')?.addEventListener('click', async () => {
    try {
      const res = await apiRequest('/api/academy/toolkits/lockout-sweep', { method: 'POST' });
      showAlert(`Sweep completed: ${res.locked_out_count} locked out, ${res.calibration_due_count} marked calibration due.`);
      await refreshAdminAcademy();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  document.getElementById('adminSignoffBody')?.addEventListener('click', async (evt) => {
    const btn = evt.target.closest('button[data-signoff-id]');
    if (!btn) return;
    try {
      await apiRequest(`/api/academy/enrollments/${btn.dataset.signoffId}/signoff`, {
        method: 'POST',
        body: JSON.stringify({ lab_score_pct: 92, safety_checklist_passed: true, remarks: 'Verified practical lab skill' }),
      });
      showAlert('Practical signoff approved and certificate issued.');
      await refreshAdminAcademy();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  document.getElementById('registerToolkitForm')?.addEventListener('submit', async (evt) => {
    evt.preventDefault();
    try {
      const payload = {
        asset_tag: document.getElementById('assetTag').value.trim(),
        tool_type: document.getElementById('toolType').value,
        brand_model: document.getElementById('brandModel').value.trim(),
        serial_number: document.getElementById('toolSerial').value.trim(),
        calibration_interval_days: Number(document.getElementById('calInterval').value),
        last_calibrated_on: document.getElementById('lastCalDate').value || null,
      };
      const created = await apiRequest('/api/academy/toolkits', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      showAlert(`Toolkit ${created.asset_tag} registered.`);
      await refreshAdminAcademy();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', refreshAdminAcademy);
  } else {
    refreshAdminAcademy();
  }
})();
