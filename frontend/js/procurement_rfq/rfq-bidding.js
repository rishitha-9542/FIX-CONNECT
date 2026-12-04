(function () {
  const token = sessionStorage.getItem('fixconnect_access_token') || '';
  let activeRfqId = null;

  function escapeHtml(value) {
    return String(value ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function showAlert(message, isError = false) {
    const box = document.getElementById('rfqAlert');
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

  async function refreshRfqWorkbench() {
    try {
      const [rfqData, rcData] = await Promise.all([
        apiRequest('/api/procurement-rfq/rfqs'),
        apiRequest('/api/procurement-rfq/rate-contracts'),
      ]);
      renderRfqs(rfqData.rfqs || []);
      renderContracts(rcData.rate_contracts || []);
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  function renderRfqs(rfqs) {
    const tbody = document.getElementById('rfqsBody');
    if (!tbody) return;
    tbody.innerHTML = rfqs.length
      ? rfqs
          .map(
            (r) => `
        <tr>
          <td>${escapeHtml(r.rfq_number)}<br/><small>${escapeHtml(r.title)}</small></td>
          <td>${escapeHtml(r.sku)} x ${escapeHtml(r.quantity_requested)}</td>
          <td>INR ${Number(r.target_unit_price).toFixed(2)}</td>
          <td>${escapeHtml(r.bid_count)}</td>
          <td><span class="fc-badge">${escapeHtml(r.status)}</span></td>
          <td><button type="button" class="fc-btn fc-btn-sm" data-eval-rfq="${escapeHtml(r.id)}">Score Bids</button></td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="6">No RFQs published yet.</td></tr>';
  }

  function renderContracts(contracts) {
    const tbody = document.getElementById('rateContractsBody');
    if (!tbody) return;
    tbody.innerHTML = contracts.length
      ? contracts
          .map(
            (c) => `
        <tr>
          <td>${escapeHtml(c.contract_number)}</td>
          <td>${escapeHtml(c.vendor_name)}</td>
          <td>${escapeHtml(c.sku)}</td>
          <td>INR ${Number(c.locked_unit_price).toFixed(2)}</td>
          <td>${escapeHtml(c.valid_to)}</td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="5">No locked rate contracts.</td></tr>';
  }

  function renderRankedBids(bids) {
    const tbody = document.getElementById('rfqEvalBody');
    if (!tbody) return;
    tbody.innerHTML = bids.length
      ? bids
          .map(
            (b) => `
        <tr>
          <td>${escapeHtml(b.bid_ref)}</td>
          <td>${escapeHtml(b.vendor_name)}</td>
          <td>${escapeHtml(b.oem_tier)}</td>
          <td>INR ${Number(b.quoted_unit_price).toFixed(2)}</td>
          <td>${escapeHtml(b.lead_time_days)}d</td>
          <td><strong>${Number(b.weighted_score).toFixed(2)}</strong></td>
          <td>
            ${
              b.bid_status !== 'AWARDED'
                ? `<button type="button" class="fc-btn fc-btn-sm" data-award-bid="${escapeHtml(b.id)}">Award &amp; Lock Rate</button>`
                : 'AWARDED'
            }
          </td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="7">Select an RFQ to inspect scored quotes.</td></tr>';
  }

  document.getElementById('createRfqForm')?.addEventListener('submit', async (evt) => {
    evt.preventDefault();
    try {
      const rfq = await apiRequest('/api/procurement-rfq/rfqs', {
        method: 'POST',
        body: JSON.stringify({
          title: document.getElementById('rfqTitle').value.trim(),
          sku: document.getElementById('rfqSku').value.trim(),
          part_description: document.getElementById('rfqDesc').value.trim(),
          quantity_requested: Number(document.getElementById('rfqQty').value),
          target_unit_price: Number(document.getElementById('rfqTarget').value),
          bidding_deadline: document.getElementById('rfqDeadline').value,
        }),
      });
      showAlert(`RFQ ${rfq.rfq_number} opened for vendor bidding.`);
      await refreshRfqWorkbench();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  document.getElementById('rfqsBody')?.addEventListener('click', async (evt) => {
    const btn = evt.target.closest('button[data-eval-rfq]');
    if (!btn) return;
    activeRfqId = Number(btn.dataset.evalRfq);
    try {
      const res = await apiRequest(`/api/procurement-rfq/rfqs/${activeRfqId}/evaluate`);
      renderRankedBids(res.ranked_bids || []);
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  document.getElementById('rfqEvalBody')?.addEventListener('click', async (evt) => {
    const btn = evt.target.closest('button[data-award-bid]');
    if (!btn || !activeRfqId) return;
    try {
      const res = await apiRequest(`/api/procurement-rfq/rfqs/${activeRfqId}/award`, {
        method: 'POST',
        body: JSON.stringify({ winning_bid_id: Number(btn.dataset.awardBid), lock_rate_contract: true }),
      });
      showAlert(`Award ${res.award.award_ref} completed & rate contract locked.`);
      await refreshRfqWorkbench();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', refreshRfqWorkbench);
  } else {
    refreshRfqWorkbench();
  }
})();
