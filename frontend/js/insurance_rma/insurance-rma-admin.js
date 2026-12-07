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
    const box = document.getElementById('adminInsAlert');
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

  async function refreshDashboard() {
    try {
      const [summary, claimData, rmaData] = await Promise.all([
        apiRequest('/api/insurance-rma/summary'),
        apiRequest('/api/insurance-rma/claims'),
        apiRequest('/api/insurance-rma/rma-orders'),
      ]);
      document.getElementById('kpiActivePolicies').textContent = String(summary.policies.active);
      document.getElementById('kpiPendingClaims').textContent = String(summary.claims.pending_review);
      document.getElementById('kpiOemRecovery').textContent = `${summary.oem_rma.recovery_pct}%`;
      renderClaims(claimData.claims || []);
      renderRmas(rmaData.rma_orders || []);
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  function renderClaims(claims) {
    const tbody = document.getElementById('adminClaimsBody');
    if (!tbody) return;
    tbody.innerHTML = claims.length
      ? claims
          .map(
            (c) => `
        <tr>
          <td>${escapeHtml(c.claim_number)}</td>
          <td>${escapeHtml(c.claim_type)}</td>
          <td>INR ${Number(c.claimed_amount).toFixed(2)}</td>
          <td>INR ${(Number(c.depreciation_deducted) + Number(c.deductible_amount)).toFixed(2)}</td>
          <td>INR ${Number(c.approved_payout).toFixed(2)}</td>
          <td>${Number(c.fraud_risk_score).toFixed(1)}</td>
          <td><span class="fc-badge">${escapeHtml(c.status)}</span></td>
          <td>
            <button type="button" class="fc-btn fc-btn-sm" data-claim-id="${escapeHtml(c.id)}" data-target="APPROVED">Approve</button>
            <button type="button" class="fc-btn fc-btn-sm" data-claim-id="${escapeHtml(c.id)}" data-target="SETTLED">Settle</button>
            <button type="button" class="fc-btn fc-btn-sm fc-btn-danger" data-claim-id="${escapeHtml(c.id)}" data-target="REJECTED">Reject</button>
          </td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="8">No claims in queue.</td></tr>';
  }

  function renderRmas(rmas) {
    const tbody = document.getElementById('adminRmaBody');
    if (!tbody) return;
    tbody.innerHTML = rmas.length
      ? rmas
          .map(
            (r) => `
        <tr>
          <td>${escapeHtml(r.rma_number)}</td>
          <td>${escapeHtml(r.oem_vendor_name)}<br/><small>${escapeHtml(r.spare_part_sku)}</small></td>
          <td>INR ${Number(r.claim_value).toFixed(2)}</td>
          <td><span class="fc-badge">${escapeHtml(r.return_status)}</span></td>
          <td>
            <button type="button" class="fc-btn fc-btn-sm" data-rma-transit="${escapeHtml(r.id)}">Dispatch</button>
            <button type="button" class="fc-btn fc-btn-sm" data-rma-credit="${escapeHtml(r.id)}" data-claim-val="${escapeHtml(r.claim_value)}">Issue Credit</button>
          </td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="5">No OEM RMAs recorded.</td></tr>';
  }

  document.getElementById('adminClaimsBody')?.addEventListener('click', async (evt) => {
    const btn = evt.target.closest('button[data-claim-id]');
    if (!btn) return;
    try {
      await apiRequest(`/api/insurance-rma/claims/${btn.dataset.claimId}/adjudicate`, {
        method: 'POST',
        body: JSON.stringify({ target_status: btn.dataset.target, adjudicator_notes: `Action: ${btn.dataset.target}` }),
      });
      showAlert(`Claim transitioned to ${btn.dataset.target}`);
      await refreshDashboard();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  document.getElementById('adminRmaBody')?.addEventListener('click', async (evt) => {
    const transitBtn = evt.target.closest('button[data-rma-transit]');
    if (transitBtn) {
      try {
        await apiRequest(`/api/insurance-rma/rma-orders/${transitBtn.dataset.rmaTransit}/transition`, {
          method: 'POST',
          body: JSON.stringify({ return_status: 'IN_TRANSIT_TO_OEM', courier_awb: `AWB-${Date.now()}` }),
        });
        showAlert('RMA marked IN_TRANSIT_TO_OEM');
        await refreshDashboard();
      } catch (err) {
        showAlert(err.message, true);
      }
      return;
    }

    const creditBtn = evt.target.closest('button[data-rma-credit]');
    if (creditBtn) {
      try {
        await apiRequest(`/api/insurance-rma/rma-orders/${creditBtn.dataset.rmaCredit}/credit-notes`, {
          method: 'POST',
          body: JSON.stringify({
            credit_amount: Number(creditBtn.dataset.claimVal),
            settlement_mode: 'INVOICE_OFFSET',
            notes: 'Full OEM vendor credit approved',
          }),
        });
        showAlert('OEM vendor credit note recorded');
        await refreshDashboard();
      } catch (err) {
        showAlert(err.message, true);
      }
    }
  });

  document.getElementById('rmaOrderForm')?.addEventListener('submit', async (evt) => {
    evt.preventDefault();
    try {
      const payload = {
        oem_vendor_name: document.getElementById('oemVendorName').value.trim(),
        spare_part_sku: document.getElementById('sparePartSku').value.trim(),
        part_description: document.getElementById('partDescription').value.trim(),
        serial_or_batch_code: document.getElementById('serialOrBatch').value.trim(),
        fault_code: document.getElementById('faultCode').value,
        quantity: Number(document.getElementById('rmaQty').value),
        unit_cost: Number(document.getElementById('rmaUnitCost').value),
      };
      const rma = await apiRequest('/api/insurance-rma/rma-orders', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      showAlert(`RMA ${rma.rma_number} logged.`);
      await refreshDashboard();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', refreshDashboard);
  } else {
    refreshDashboard();
  }
})();
