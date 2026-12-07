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
    const box = document.getElementById('grnAlert');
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

  async function refreshWarehouse() {
    try {
      const [binsData, grnsData, claimsData] = await Promise.all([
        apiRequest('/api/grn-warehouse/bins'),
        apiRequest('/api/grn-warehouse/grns'),
        apiRequest('/api/grn-warehouse/variance-claims'),
      ]);
      renderBins(binsData.bins || []);
      renderGrns(grnsData.grns || [], binsData.bins || []);
      renderClaims(claimsData.claims || []);
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  function renderBins(bins) {
    const tbody = document.getElementById('binsBody');
    if (!tbody) return;
    tbody.innerHTML = bins.length
      ? bins
          .map(
            (b) => `
        <tr>
          <td><code>${escapeHtml(b.bin_code)}</code></td>
          <td>${escapeHtml(b.zone_type)}</td>
          <td>${escapeHtml(b.available_units)} / ${escapeHtml(b.capacity_units)}</td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="3">No warehouse bins registered.</td></tr>';
  }

  function renderGrns(grns, bins) {
    const tbody = document.getElementById('grnsBody');
    if (!tbody) return;
    const defaultBinId = bins.length ? bins[0].id : '';
    tbody.innerHTML = grns.length
      ? grns
          .map(
            (g) => `
        <tr>
          <td>${escapeHtml(g.grn_number)}</td>
          <td>${escapeHtml(g.vendor_name)}<br/><small>${escapeHtml(g.sku)}</small></td>
          <td>${escapeHtml(g.expected_qty)} / ${escapeHtml(g.received_qty)}</td>
          <td>${escapeHtml(g.accepted_qty)} / ${escapeHtml(g.rejected_qty)}</td>
          <td><span class="fc-badge">${escapeHtml(g.status)}</span></td>
          <td>
            ${
              g.status === 'DOCK_RECEIVED'
                ? `<button type="button" class="fc-btn fc-btn-sm" data-qc-grn="${escapeHtml(g.id)}" data-bin-id="${escapeHtml(defaultBinId)}">Pass Dock QC</button>`
                : ''
            }
          </td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="6">No GRNs recorded yet.</td></tr>';
  }

  function renderClaims(claims) {
    const tbody = document.getElementById('varianceClaimsBody');
    if (!tbody) return;
    tbody.innerHTML = claims.length
      ? claims
          .map(
            (c) => `
        <tr>
          <td>${escapeHtml(c.claim_ref)}</td>
          <td>${escapeHtml(c.variance_type)}</td>
          <td>${escapeHtml(c.discrepancy_qty)}</td>
          <td>INR ${Number(c.claim_amount).toFixed(2)}</td>
          <td><span class="fc-badge">${escapeHtml(c.status)}</span></td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="5">No variance claims generated.</td></tr>';
  }

  document.getElementById('grnCreateForm')?.addEventListener('submit', async (evt) => {
    evt.preventDefault();
    try {
      const res = await apiRequest('/api/grn-warehouse/grns', {
        method: 'POST',
        body: JSON.stringify({
          po_reference: document.getElementById('poRef').value.trim(),
          vendor_name: document.getElementById('vendorName').value.trim(),
          invoice_number: document.getElementById('invoiceNumber').value.trim(),
          sku: document.getElementById('grnSku').value.trim(),
          part_description: document.getElementById('grnDesc').value.trim(),
          expected_qty: Number(document.getElementById('expectedQty').value),
          received_qty: Number(document.getElementById('receivedQty').value),
          unit_cost: Number(document.getElementById('unitCost').value),
        }),
      });
      showAlert(`GRN ${res.grn.grn_number} logged at dock.`);
      await refreshWarehouse();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  document.getElementById('binCreateForm')?.addEventListener('submit', async (evt) => {
    evt.preventDefault();
    try {
      const bin = await apiRequest('/api/grn-warehouse/bins', {
        method: 'POST',
        body: JSON.stringify({
          bin_code: document.getElementById('binCode').value.trim(),
          zone_type: document.getElementById('zoneType').value,
          aisle: 'A1',
          rack_level: 'L2',
          capacity_units: Number(document.getElementById('binCapacity').value),
        }),
      });
      showAlert(`Warehouse bin ${bin.bin_code} added.`);
      await refreshWarehouse();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  document.getElementById('grnsBody')?.addEventListener('click', async (evt) => {
    const btn = evt.target.closest('button[data-qc-grn]');
    if (!btn) return;
    try {
      const payload = { defects_found: 0, aql_threshold_pct: 2.5 };
      if (btn.dataset.binId) {
        payload.target_bin_id = Number(btn.dataset.binId);
      }
      const res = await apiRequest(`/api/grn-warehouse/grns/${btn.dataset.qcGrn}/qc`, {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      showAlert(`QC verdict: ${res.inspection.lot_verdict}`);
      await refreshWarehouse();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', refreshWarehouse);
  } else {
    refreshWarehouse();
  }
})();
