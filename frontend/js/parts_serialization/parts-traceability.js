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
    const box = document.getElementById('partsAdminAlert');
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

  async function loadUnits() {
    try {
      const data = await apiRequest('/api/parts-serial/units');
      renderUnits(data.units || []);
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  function renderUnits(units) {
    const tbody = document.getElementById('partsUnitsBody');
    if (!tbody) return;
    tbody.innerHTML = units.length
      ? units
          .map(
            (u) => `
        <tr>
          <td><code>${escapeHtml(u.serial_number)}</code></td>
          <td>${escapeHtml(u.sku)}<br/><small>${escapeHtml(u.part_name)}</small></td>
          <td>${escapeHtml(u.custody_holder_type)}</td>
          <td>${u.installed_booking_id ? escapeHtml(u.installed_booking_id) : u.assigned_technician_id ? `Tech #${escapeHtml(u.assigned_technician_id)}` : '-'}</td>
          <td><span class="fc-badge">${escapeHtml(u.status)}</span></td>
          <td>
            ${
              u.status === 'IN_DEPOT'
                ? `<button type="button" class="fc-btn fc-btn-sm" data-quarantine-id="${escapeHtml(u.id)}">Quarantine</button>`
                : ''
            }
          </td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="6">No serialized units minted yet.</td></tr>';
  }

  document.getElementById('mintBatchForm')?.addEventListener('submit', async (evt) => {
    evt.preventDefault();
    try {
      const res = await apiRequest('/api/parts-serial/units/mint', {
        method: 'POST',
        body: JSON.stringify({
          sku: document.getElementById('mintSku').value.trim(),
          part_name: document.getElementById('mintName').value.trim(),
          batch_number: document.getElementById('mintBatch').value.trim(),
          quantity: Number(document.getElementById('mintQty').value),
          start_sequence: Date.now() % 10000,
          unit_cost: Number(document.getElementById('mintCost').value),
        }),
      });
      showAlert(`Minted ${res.count} GS1 serialized unit(s).`);
      await loadUnits();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  document.getElementById('traceForm')?.addEventListener('submit', async (evt) => {
    evt.preventDefault();
    try {
      const ref = document.getElementById('traceSerialInput').value.trim();
      const trace = await apiRequest(`/api/parts-serial/units/${encodeURIComponent(ref)}/trace`);
      const list = document.getElementById('traceTimelineList');
      if (list) {
        list.innerHTML = (trace.custody_timeline || [])
          .map(
            (ev) =>
              `<li><strong>${escapeHtml(ev.event_type)}</strong>: ${escapeHtml(ev.from_location)} -> ${escapeHtml(ev.to_location)} (${escapeHtml(ev.notes || '')})</li>`
          )
          .join('');
      }
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  document.getElementById('partsUnitsBody')?.addEventListener('click', async (evt) => {
    const btn = evt.target.closest('button[data-quarantine-id]');
    if (!btn) return;
    try {
      await apiRequest(`/api/parts-serial/units/${btn.dataset.quarantineId}/quarantine`, {
        method: 'POST',
        body: JSON.stringify({ defect_category: 'DOA_FACTORY', severity: 'MEDIUM', reason_notes: 'Admin QC hold' }),
      });
      showAlert('Unit quarantined.');
      await loadUnits();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', loadUnits);
  } else {
    loadUnits();
  }
})();
