(function () {
  function getToken() {
    return sessionStorage.getItem('fixconnect_access_token') || '';
  }

  function escapeHtml(value) {
    return String(value ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function formatInr(value) {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      maximumFractionDigits: 2,
    }).format(Number(value || 0));
  }

  function showAlert(message, isError = false) {
    const box = document.getElementById('campaignAlert');
    if (!box) return;
    box.textContent = message;
    box.style.display = 'block';
    box.style.padding = '12px 16px';
    box.style.borderRadius = '8px';
    box.style.border = isError ? '1px solid #fecaca' : '1px solid #bbf7d0';
    box.style.background = isError ? '#fef2f2' : '#f0fdf4';
    box.style.color = isError ? '#b91c1c' : '#166534';
  }

  async function apiRequest(url, options = {}) {
    const token = getToken();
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

  function setDefaultValidityWindow() {
    const fromEl = document.getElementById('validFrom');
    const toEl = document.getElementById('validTo');
    if (!fromEl || !toEl) return;
    const now = new Date();
    const later = new Date(now.getTime() + 30 * 24 * 60 * 60 * 1000);
    fromEl.value = now.toISOString().slice(0, 16);
    toEl.value = later.toISOString().slice(0, 16);
  }

  async function refreshDashboard() {
    const channel = document.getElementById('filterChannel')?.value || '';
    const status = document.getElementById('filterStatus')?.value || '';
    const search = document.getElementById('filterSearch')?.value?.trim() || '';

    const params = new URLSearchParams();
    if (channel) params.set('channel', channel);
    if (status) params.set('status', status);
    if (search) params.set('search', search);

    const listUrl = `/api/campaigns/campaigns${params.toString() ? `?${params.toString()}` : ''}`;
    const analyticsUrl = channel
      ? `/api/campaigns/analytics?channel=${encodeURIComponent(channel)}`
      : '/api/campaigns/analytics';

    try {
      const [listData, analyticsData] = await Promise.all([
        apiRequest(listUrl),
        apiRequest(analyticsUrl),
      ]);
      renderKpis(analyticsData);
      renderChannelBreakdown(analyticsData.channel_breakdown || []);
      renderCampaigns(listData.campaigns || []);
      renderRedemptions(analyticsData.recent_redemptions || []);
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  function renderKpis(analytics) {
    document.getElementById('kpiActiveCampaigns').textContent = String(analytics.active_campaigns ?? 0);
    document.getElementById('kpiCampaignTotals').textContent = `${analytics.total_campaigns ?? 0} total (${analytics.exhausted_campaigns ?? 0} exhausted)`;
    document.getElementById('kpiBudgetConsumed').textContent = formatInr(analytics.consumed_budget_inr ?? 0);
    document.getElementById('kpiBudgetUtilPct').textContent = `${Number(analytics.budget_utilization_pct ?? 0).toFixed(1)}% of ${formatInr(analytics.total_budget_inr ?? 0)}`;
    document.getElementById('kpiTotalRedemptions').textContent = String(analytics.total_redemptions ?? 0);
    document.getElementById('kpiDiscountGiven').textContent = `${formatInr(analytics.total_discount_inr ?? 0)} discount granted`;
    document.getElementById('kpiInfluencedGmv').textContent = formatInr(analytics.gross_order_value_inr ?? 0);
    document.getElementById('kpiDiscountGmvRatio').textContent = `${Number(analytics.discount_to_gmv_pct ?? 0).toFixed(2)}% discount-to-GMV`;
  }

  function renderChannelBreakdown(rows) {
    const tbody = document.getElementById('channelBreakdownBody');
    if (!tbody) return;
    tbody.innerHTML = rows.length
      ? rows
          .map(
            (row) => `
          <tr>
            <td><strong>${escapeHtml(row.channel)}</strong></td>
            <td>${escapeHtml(row.campaign_count)}</td>
            <td>${escapeHtml(row.redemptions)}</td>
            <td>${escapeHtml(formatInr(row.discount_inr))}</td>
            <td>${escapeHtml(formatInr(row.gmv_inr))}</td>
          </tr>`
          )
          .join('')
      : '<tr><td colspan="5">No channel data available yet.</td></tr>';
  }

  function renderCampaigns(campaigns) {
    const tbody = document.getElementById('campaignsBody');
    if (!tbody) return;
    tbody.innerHTML = campaigns.length
      ? campaigns
          .map((c) => {
            const couponsHtml = (c.coupons || [])
              .map((cp) => `<code>${escapeHtml(cp.coupon_code)}</code> (${escapeHtml(cp.usage_count)})`)
              .join(', ');
            const offerText =
              c.discount_type === 'PERCENTAGE'
                ? `${c.discount_value}% off (cap ${c.max_discount_inr ? formatInr(c.max_discount_inr) : 'none'})`
                : `${formatInr(c.discount_value)} flat off`;
            const cities = c.allowed_cities?.length ? c.allowed_cities.join(', ') : 'All Cities';
            const cats = c.allowed_categories?.length ? c.allowed_categories.join(', ') : 'All Categories';

            const canActivate = c.status === 'DRAFT' || c.status === 'PAUSED';
            const canPause = c.status === 'ACTIVE';
            const canExpire = c.status !== 'EXPIRED';

            return `
          <tr>
            <td>
              <strong>${escapeHtml(c.campaign_code)}</strong><br />
              <small>${escapeHtml(c.name)}</small><br />
              <small>Coupons: ${couponsHtml || 'None'}</small>
            </td>
            <td><span>${escapeHtml(c.channel)}</span></td>
            <td>
              ${escapeHtml(offerText)}<br />
              <small>Min order: ${escapeHtml(formatInr(c.min_order_inr))}</small>
            </td>
            <td>
              <small>${escapeHtml(cities)}</small><br />
              <small>${escapeHtml(cats)}</small>
            </td>
            <td>
              ${escapeHtml(formatInr(c.consumed_budget_inr))} / ${escapeHtml(formatInr(c.total_budget_inr))}<br />
              <small>${escapeHtml(Number(c.budget_utilization_pct || 0).toFixed(1))}% used</small>
            </td>
            <td>
              ${escapeHtml(c.current_global_uses)} / ${escapeHtml(c.max_global_uses)}<br />
              <small>Max ${escapeHtml(c.max_uses_per_customer)}/cust</small>
            </td>
            <td><strong>${escapeHtml(c.status)}</strong></td>
            <td>
              <div style="display:flex;gap:4px;flex-wrap:wrap;">
                ${canActivate ? `<button type="button" class="fc-btn fc-btn-sm fc-btn-secondary" data-status-id="${escapeHtml(c.id)}" data-next-status="ACTIVE">Activate</button>` : ''}
                ${canPause ? `<button type="button" class="fc-btn fc-btn-sm fc-btn-outline" data-status-id="${escapeHtml(c.id)}" data-next-status="PAUSED">Pause</button>` : ''}
                ${canExpire ? `<button type="button" class="fc-btn fc-btn-sm fc-btn-danger" data-status-id="${escapeHtml(c.id)}" data-next-status="EXPIRED">Expire</button>` : ''}
              </div>
            </td>
          </tr>`;
          })
          .join('')
      : '<tr><td colspan="8">No campaigns found. Click "Sync Loyalty Coupons" or create a campaign.</td></tr>';
  }

  function renderRedemptions(logs) {
    const tbody = document.getElementById('redemptionsBody');
    if (!tbody) return;
    tbody.innerHTML = logs.length
      ? logs
          .map(
            (r) => `
          <tr>
            <td><code>${escapeHtml(r.redemption_ref)}</code></td>
            <td><code>${escapeHtml(r.coupon_code)}</code><br /><small>${escapeHtml(r.campaign_code || '')}</small></td>
            <td>User #${escapeHtml(r.customer_id)}${r.booking_id ? ` (BK #${escapeHtml(r.booking_id)})` : ''}</td>
            <td>${escapeHtml(r.city || '-')}<br /><small>${escapeHtml(r.appliance_category || '-')}</small></td>
            <td>${escapeHtml(formatInr(r.order_amount_inr))}</td>
            <td><strong>-${escapeHtml(formatInr(r.discount_applied_inr))}</strong></td>
            <td><small>${escapeHtml(r.redeemed_at || '')}</small></td>
          </tr>`
          )
          .join('')
      : '<tr><td colspan="7">No coupon redemptions recorded yet.</td></tr>';
  }

  function renderQuoteBox(quote, titlePrefix = 'Quote') {
    const box = document.getElementById('quoteResultBox');
    if (!box) return;
    box.style.display = 'block';
    box.innerHTML = `
      <div><strong>${escapeHtml(titlePrefix)}:</strong> ${escapeHtml(quote.eligible ? 'ELIGIBLE' : 'INELIGIBLE')} (${escapeHtml(quote.reason_code)})</div>
      <div style="margin-top:4px;">${escapeHtml(quote.message || '')}</div>
      <div style="margin-top:6px;">
        Order: <strong>${escapeHtml(formatInr(quote.order_amount_inr))}</strong> |
        Discount: <strong>${escapeHtml(formatInr(quote.discount_inr))}</strong> |
        Net Payable: <strong>${escapeHtml(formatInr(quote.net_payable_inr))}</strong>
      </div>
    `;
  }

  async function handleCreateCampaign(event) {
    event.preventDefault();
    const rawCoupons = document.getElementById('couponCodes').value.trim();
    const payload = {
      campaign_code: document.getElementById('campaignCode').value.trim(),
      name: document.getElementById('campaignName').value.trim(),
      channel: document.getElementById('channel').value,
      discount_type: document.getElementById('discountType').value,
      discount_value: document.getElementById('discountValue').value,
      max_discount_inr: document.getElementById('maxDiscountInr').value || null,
      min_order_inr: document.getElementById('minOrderInr').value,
      total_budget_inr: document.getElementById('totalBudgetInr').value,
      max_global_uses: document.getElementById('maxGlobalUses').value,
      max_uses_per_customer: document.getElementById('maxUsesPerCustomer').value,
      allowed_cities: document.getElementById('allowedCities').value,
      allowed_categories: document.getElementById('allowedCategories').value,
      valid_from: document.getElementById('validFrom').value,
      valid_to: document.getElementById('validTo').value,
      ...(rawCoupons ? { coupon_codes: rawCoupons } : {}),
    };

    try {
      const created = await apiRequest('/api/campaigns/campaigns', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      showAlert(`Campaign ${created.campaign_code} launched successfully.`);
      event.target.reset();
      setDefaultValidityWindow();
      await refreshDashboard();
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  function buildSimulatorPayload() {
    const payload = {
      coupon_code: document.getElementById('simCouponCode').value.trim(),
      order_amount_inr: document.getElementById('simOrderAmount').value,
      city: document.getElementById('simCity').value.trim() || null,
      appliance_category: document.getElementById('simCategory').value.trim() || null,
    };
    const custId = document.getElementById('simCustomerId').value.trim();
    const bookingId = document.getElementById('simBookingId').value.trim();
    if (custId) payload.customer_id = Number(custId);
    if (bookingId) payload.booking_id = Number(bookingId);
    return payload;
  }

  async function handleValidateQuote(event) {
    event.preventDefault();
    try {
      const quote = await apiRequest('/api/campaigns/validate', {
        method: 'POST',
        body: JSON.stringify(buildSimulatorPayload()),
      });
      renderQuoteBox(quote, 'Validation');
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  async function handleRedeemCoupon() {
    try {
      const result = await apiRequest('/api/campaigns/redeem', {
        method: 'POST',
        body: JSON.stringify(buildSimulatorPayload()),
      });
      renderQuoteBox(
        {
          ...result.quote,
          message: `Redeemed ${result.redemption.redemption_ref}${result.quote.auto_exhausted ? ' (Campaign auto-exhausted)' : ''}`,
        },
        'Redeemed'
      );
      showAlert(`Coupon redeemed: ${result.redemption.redemption_ref}`);
      await refreshDashboard();
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  async function handleExportCsv() {
    try {
      const token = getToken();
      const response = await fetch('/api/campaigns/analytics.csv', {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!response.ok) {
        throw new Error(`CSV export failed (${response.status})`);
      }
      const csvText = await response.text();
      const blob = new Blob([csvText], { type: 'text/csv;charset=utf-8;' });
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'campaign_redemptions.csv';
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    setDefaultValidityWindow();

    document.getElementById('campaignCreateForm')?.addEventListener('submit', handleCreateCampaign);
    document.getElementById('quoteValidateForm')?.addEventListener('submit', handleValidateQuote);
    document.getElementById('simRedeemBtn')?.addEventListener('click', handleRedeemCoupon);
    document.getElementById('exportCsvBtn')?.addEventListener('click', handleExportCsv);

    document.getElementById('syncDefaultsBtn')?.addEventListener('click', async () => {
      try {
        const res = await apiRequest('/api/campaigns/campaigns/sync-defaults', { method: 'POST' });
        showAlert(`Synced ${res.source_coupon_count} canonical loyalty coupon(s).`);
        await refreshDashboard();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    document.getElementById('refreshCampaignsBtn')?.addEventListener('click', refreshDashboard);
    document.getElementById('filterChannel')?.addEventListener('change', refreshDashboard);
    document.getElementById('filterStatus')?.addEventListener('change', refreshDashboard);

    document.getElementById('campaignsBody')?.addEventListener('click', async (event) => {
      const btn = event.target.closest('button[data-status-id]');
      if (!btn) return;
      const campaignId = btn.getAttribute('data-status-id');
      const nextStatus = btn.getAttribute('data-next-status');
      try {
        await apiRequest(`/api/campaigns/campaigns/${encodeURIComponent(campaignId)}/status`, {
          method: 'PATCH',
          body: JSON.stringify({ status: nextStatus }),
        });
        showAlert(`Campaign #${campaignId} updated to ${nextStatus}.`);
        await refreshDashboard();
      } catch (err) {
        showAlert(err.message, true);
      }
    });

    refreshDashboard();
  });
})();
