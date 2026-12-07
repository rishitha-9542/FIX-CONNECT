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
    const box = document.getElementById('protectionAlert');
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

  function readPolicyFormPayload() {
    return {
      appliance_category: document.getElementById('applianceCategory').value,
      brand_name: document.getElementById('brandName').value.trim(),
      model_number: document.getElementById('modelNumber').value.trim(),
      serial_number: document.getElementById('serialNumber').value.trim(),
      invoice_value: Number(document.getElementById('invoiceValue').value),
      purchase_date: document.getElementById('purchaseDate').value,
      coverage_tier: document.getElementById('coverageTier').value,
    };
  }

  async function loadPoliciesAndClaims() {
    try {
      const [polData, clmData] = await Promise.all([
        apiRequest('/api/insurance-rma/policies'),
        apiRequest('/api/insurance-rma/claims'),
      ]);
      renderPolicies(polData.policies || []);
      renderClaims(clmData.claims || []);
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  function renderPolicies(policies) {
    const tbody = document.getElementById('customerPoliciesBody');
    const select = document.getElementById('claimPolicySelect');
    if (!tbody || !select) return;

    tbody.innerHTML = policies.length
      ? policies
          .map(
            (p) => `
        <tr>
          <td>${escapeHtml(p.policy_number)}</td>
          <td>${escapeHtml(p.brand_name)} ${escapeHtml(p.model_number)} (${escapeHtml(p.appliance_category)})</td>
          <td>${escapeHtml(p.serial_number)}</td>
          <td>${escapeHtml(p.coverage_tier)}</td>
          <td>INR ${Number(p.remaining_coverage || 0).toFixed(2)}</td>
          <td>${escapeHtml(p.start_date)} to ${escapeHtml(p.end_date)}</td>
          <td><span class="fc-badge">${escapeHtml(p.status)}</span></td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="7">No protection policies enrolled yet.</td></tr>';

    const active = policies.filter((p) => p.status === 'ACTIVE');
    select.innerHTML = active.length
      ? active
          .map(
            (p) =>
              `<option value="${escapeHtml(p.id)}">${escapeHtml(p.policy_number)} - ${escapeHtml(p.brand_name)} (${escapeHtml(p.serial_number)})</option>`
          )
          .join('')
      : '<option value="">No active policies</option>';
  }

  function renderClaims(claims) {
    const tbody = document.getElementById('customerClaimsBody');
    if (!tbody) return;
    tbody.innerHTML = claims.length
      ? claims
          .map(
            (c) => `
        <tr>
          <td>${escapeHtml(c.claim_number)}</td>
          <td>${escapeHtml(c.claim_type)}</td>
          <td>${escapeHtml(c.incident_date)}</td>
          <td>INR ${Number(c.claimed_amount || 0).toFixed(2)}</td>
          <td>INR ${Number(c.approved_payout || 0).toFixed(2)}</td>
          <td>${Number(c.fraud_risk_score || 0).toFixed(1)}</td>
          <td><span class="fc-badge">${escapeHtml(c.status)}</span></td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="7">No claims submitted yet.</td></tr>';
  }

  document.getElementById('previewQuoteBtn')?.addEventListener('click', async () => {
    try {
      const quote = await apiRequest('/api/insurance-rma/quotes', {
        method: 'POST',
        body: JSON.stringify(readPolicyFormPayload()),
      });
      const box = document.getElementById('quotePreviewBox');
      if (box) {
        box.innerHTML = `Annual Premium: <strong>INR ${Number(quote.annual_premium).toFixed(2)}</strong> | Limit: <strong>INR ${Number(quote.coverage_limit).toFixed(2)}</strong> | Deductible: ${escapeHtml(quote.deductible_pct)}% | Waiting Period: ${escapeHtml(quote.waiting_period_days)} days`;
      }
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  document.getElementById('policyQuoteForm')?.addEventListener('submit', async (evt) => {
    evt.preventDefault();
    try {
      const created = await apiRequest('/api/insurance-rma/policies', {
        method: 'POST',
        body: JSON.stringify(readPolicyFormPayload()),
      });
      showAlert(`Policy ${created.policy_number} activated.`);
      await loadPoliciesAndClaims();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  document.getElementById('claimSubmitForm')?.addEventListener('submit', async (evt) => {
    evt.preventDefault();
    try {
      const payload = {
        policy_id: Number(document.getElementById('claimPolicySelect').value),
        claim_type: document.getElementById('claimType').value,
        incident_date: document.getElementById('incidentDate').value,
        claimed_amount: Number(document.getElementById('claimedAmount').value),
        description: document.getElementById('claimDescription').value.trim(),
      };
      const claim = await apiRequest('/api/insurance-rma/claims', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      showAlert(`Claim ${claim.claim_number} submitted (${claim.status}).`);
      await loadPoliciesAndClaims();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', loadPoliciesAndClaims);
  } else {
    loadPoliciesAndClaims();
  }
})();
