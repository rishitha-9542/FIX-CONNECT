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
    const box = document.getElementById('vanStockAlert');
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

  async function refreshVanStock() {
    try {
      const data = await apiRequest('/api/parts-serial/units');
      renderVanUnits(data.units || []);
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  function renderVanUnits(units) {
    const tbody = document.getElementById('vanUnitsBody');
    if (!tbody) return;
    tbody.innerHTML = units.length
      ? units
          .map(
            (u) => `
        <tr>
          <td><code>${escapeHtml(u.serial_number)}</code></td>
          <td>${escapeHtml(u.sku)}<br/><small>${escapeHtml(u.part_name)}</small></td>
          <td><code>${escapeHtml(u.composite_barcode_text)}</code></td>
          <td><span class="fc-badge">${escapeHtml(u.status)}</span></td>
          <td>
            ${
              u.status === 'IN_VAN_STOCK'
                ? `<button type="button" class="fc-btn fc-btn-sm" data-scan-id="${escapeHtml(u.id)}" data-barcode="${escapeHtml(u.composite_barcode_text)}">Verify Scan</button>
                   <button type="button" class="fc-btn fc-btn-sm" data-install-id="${escapeHtml(u.id)}">Install on Job</button>`
                : escapeHtml(u.installed_booking_id || '-')
            }
          </td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="5">No serialized spares currently checked out to van.</td></tr>';
  }

  document.getElementById('vanUnitsBody')?.addEventListener('click', async (evt) => {
    const scanBtn = evt.target.closest('button[data-scan-id]');
    if (scanBtn) {
      try {
        const res = await apiRequest(`/api/parts-serial/units/${scanBtn.dataset.scanId}/scan-verify`, {
          method: 'POST',
          body: JSON.stringify({ scanned_raw_string: scanBtn.dataset.barcode }),
        });
        showAlert(`Scan check: ${res.scan_verification.status}`);
      } catch (err) {
        showAlert(err.message, true);
      }
      return;
    }

    const instBtn = evt.target.closest('button[data-install-id]');
    if (instBtn) {
      const bookingId = window.prompt('Enter Booking ID for spare installation:', 'FC-BK-2026-101');
      if (!bookingId) return;
      try {
        await apiRequest(`/api/parts-serial/units/${instBtn.dataset.installId}/consume`, {
          method: 'POST',
          body: JSON.stringify({ booking_id: bookingId.trim(), warranty_months: 6 }),
        });
        showAlert(`Spare installed on booking ${bookingId}.`);
        await refreshVanStock();
      } catch (err) {
        showAlert(err.message, true);
      }
    }
  });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', refreshVanStock);
  } else {
    refreshVanStock();
  }
})();
