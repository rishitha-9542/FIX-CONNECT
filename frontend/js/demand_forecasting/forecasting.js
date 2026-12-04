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

  function formatInr(value) {
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      maximumFractionDigits: 0,
    }).format(Number(value || 0));
  }

  function showAlert(message, isError = false) {
    const box = document.getElementById('forecastAlert');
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
    const category = document.getElementById('filterCategory')?.value || '';
    const profileQuery = category
      ? `/api/demand-forecasting/profiles?seasonal_category=${encodeURIComponent(category)}`
      : '/api/demand-forecasting/profiles';

    try {
      const [profilesData, matrixData, proposalsData] = await Promise.all([
        apiRequest(profileQuery),
        apiRequest('/api/demand-forecasting/matrix'),
        apiRequest('/api/demand-forecasting/proposals'),
      ]);

      const profiles = profilesData.profiles || [];
      const proposals = proposalsData.proposals || [];
      renderKpis(matrixData, proposals);
      renderMatrix(matrixData.matrix || []);
      renderProfiles(profiles);
      renderProposals(proposals);
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  function renderKpis(matrixData, proposals) {
    const pendingCount = proposals.filter((p) => p.status === 'PENDING_APPROVAL').length;
    document.getElementById('kpiActiveSkus').textContent = String(matrixData.total_active_skus ?? 0);
    document.getElementById('kpiBelowRop').textContent = String(matrixData.below_rop_skus ?? 0);
    document.getElementById('kpiPendingProposals').textContent = String(pendingCount);
    document.getElementById('kpiAnnualValue').textContent = formatInr(matrixData.total_annual_usage_value ?? 0);
  }

  function renderMatrix(cells) {
    const tbody = document.getElementById('matrixBody');
    if (!tbody) return;
    tbody.innerHTML = cells.length
      ? cells
          .map(
            (cell) => `
        <tr>
          <td><strong>${escapeHtml(cell.segment)}</strong></td>
          <td>${escapeHtml(cell.sku_count)}</td>
          <td>${escapeHtml(cell.below_rop_count)}</td>
          <td>${escapeHtml(formatInr(cell.annual_usage_value))}</td>
          <td><small>${escapeHtml(cell.policy?.strategy || '')}</small></td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="5">No matrix segments available.</td></tr>';
  }

  function renderProfiles(profiles) {
    const tbody = document.getElementById('profilesBody');
    if (!tbody) return;
    tbody.innerHTML = profiles.length
      ? profiles
          .map(
            (p) => `
        <tr>
          <td>
            <code>${escapeHtml(p.sku)}</code><br />
            <small>${escapeHtml(p.part_name)} (${escapeHtml(p.warehouse_code)})</small>
          </td>
          <td><small>${escapeHtml(p.seasonal_category)}</small></td>
          <td><span class="fc-badge">${escapeHtml(p.abc_xyz_class)}</span></td>
          <td>${escapeHtml(p.current_on_hand)} ${p.below_rop ? '<span class="fc-badge">LOW</span>' : ''}</td>
          <td>${escapeHtml(p.safety_stock_units)} / ${escapeHtml(p.reorder_point_units)}</td>
          <td>${escapeHtml(p.eoq_units)}</td>
          <td>${escapeHtml(formatInr(p.annual_usage_value))}</td>
          <td>
            <button type="button" class="fc-btn fc-btn-sm" data-run-forecast="${escapeHtml(p.id)}" data-sku="${escapeHtml(p.sku)}">Run Forecast</button>
            <button type="button" class="fc-btn fc-btn-sm" data-adjust-stock="${escapeHtml(p.id)}" data-on-hand="${escapeHtml(p.current_on_hand)}">Stock</button>
          </td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="8">No spare demand profiles registered yet.</td></tr>';
  }

  function renderForecastMonths(sku, runRef, months) {
    const titleEl = document.getElementById('forecastCurveTitle');
    if (titleEl) {
      titleEl.textContent = `12-Month Seasonal Forecast: ${sku} (${runRef})`;
    }
    const tbody = document.getElementById('forecastMonthsBody');
    if (!tbody) return;
    const monthNames = [
      '', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
      'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec',
    ];
    tbody.innerHTML = months.length
      ? months
          .map(
            (m) => `
        <tr>
          <td>${escapeHtml(monthNames[m.forecast_month_num] || m.forecast_month_num)}</td>
          <td>${escapeHtml(Number(m.seasonal_index).toFixed(2))}x</td>
          <td><strong>${escapeHtml(m.projected_monthly_units)}</strong></td>
          <td><span class="fc-badge">${escapeHtml(m.demand_intensity)}</span></td>
          <td>${escapeHtml(Number(m.recommended_stock_cover_days).toFixed(1))} d</td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="5">No monthly projections available.</td></tr>';
  }

  function renderProposals(proposals) {
    const tbody = document.getElementById('proposalsBody');
    if (!tbody) return;
    tbody.innerHTML = proposals.length
      ? proposals
          .map(
            (pr) => `
        <tr>
          <td><code>${escapeHtml(pr.proposal_ref)}</code></td>
          <td>${escapeHtml(pr.sku || pr.profile_id)}<br /><small>Stock ${escapeHtml(pr.current_stock_at_trigger)} / ROP ${escapeHtml(pr.reorder_point)}</small></td>
          <td>${escapeHtml(pr.proposed_qty)} units<br /><small>${escapeHtml(formatInr(pr.estimated_order_value))}</small></td>
          <td><span class="fc-badge">${escapeHtml(pr.urgency)}</span></td>
          <td><span class="fc-badge">${escapeHtml(pr.status)}</span></td>
          <td>
            ${
              pr.status === 'PENDING_APPROVAL'
                ? `<button type="button" class="fc-btn fc-btn-sm" data-review-id="${escapeHtml(pr.id)}" data-decision="APPROVED_FOR_PO">Approve</button>
                   <button type="button" class="fc-btn fc-btn-sm" data-review-id="${escapeHtml(pr.id)}" data-decision="DISMISSED">Dismiss</button>`
                : '<small>Reviewed</small>'
            }
          </td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="6">No replenishment proposals queued.</td></tr>';
  }

  document.getElementById('profileCreateForm')?.addEventListener('submit', async (evt) => {
    evt.preventDefault();
    try {
      const payload = {
        sku: document.getElementById('sku').value.trim(),
        part_name: document.getElementById('partName').value.trim(),
        seasonal_category: document.getElementById('seasonalCategory').value,
        warehouse_code: document.getElementById('warehouseCode').value.trim(),
        avg_daily_demand: Number(document.getElementById('avgDailyDemand').value),
        demand_std_dev: Number(document.getElementById('demandStdDev').value),
        lead_time_days: Number(document.getElementById('leadTimeDays').value),
        lead_time_std_dev: Number(document.getElementById('leadTimeStdDev').value),
        unit_cost: Number(document.getElementById('unitCost').value),
        ordering_cost: Number(document.getElementById('orderingCost').value),
        holding_rate_pct: Number(document.getElementById('holdingRatePct').value),
        current_on_hand: Number(document.getElementById('currentOnHand').value),
        service_level: Number(document.getElementById('serviceLevel').value),
      };
      const res = await apiRequest('/api/demand-forecasting/profiles', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      showAlert(
        `Profile saved for ${res.profile.sku}: SS=${res.profile.safety_stock_units}, ROP=${res.profile.reorder_point_units}, EOQ=${res.profile.eoq_units} (${res.profile.abc_xyz_class}).`
      );
      evt.target.reset();
      await refreshDashboard();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  document.getElementById('filterCategory')?.addEventListener('change', () => {
    refreshDashboard();
  });

  document.getElementById('reclassifyMatrixBtn')?.addEventListener('click', async () => {
    try {
      const res = await apiRequest('/api/demand-forecasting/matrix/reclassify', { method: 'POST' });
      showAlert(`Pareto ABC reclassification complete (${res.updated_count} profile(s) updated).`);
      await refreshDashboard();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  document.getElementById('scanReplenishmentBtn')?.addEventListener('click', async () => {
    try {
      const res = await apiRequest('/api/demand-forecasting/replenishment/scan', {
        method: 'POST',
        body: JSON.stringify({ include_planned: false }),
      });
      showAlert(`Replenishment scan evaluated ${res.evaluated_count} profile(s); created ${res.created_count} proposal(s).`);
      await refreshDashboard();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  document.getElementById('profilesBody')?.addEventListener('click', async (evt) => {
    const forecastBtn = evt.target.closest('[data-run-forecast]');
    if (forecastBtn) {
      const profileId = forecastBtn.getAttribute('data-run-forecast');
      const sku = forecastBtn.getAttribute('data-sku');
      try {
        const res = await apiRequest(`/api/demand-forecasting/profiles/${profileId}/forecast`, {
          method: 'POST',
          body: JSON.stringify({ horizon_months: 12 }),
        });
        renderForecastMonths(sku, res.run_ref, res.months || []);
        showAlert(`12-month seasonal forecast (${res.run_ref}) generated for ${sku}.`);
      } catch (err) {
        showAlert(err.message, true);
      }
      return;
    }

    const stockBtn = evt.target.closest('[data-adjust-stock]');
    if (stockBtn) {
      const profileId = stockBtn.getAttribute('data-adjust-stock');
      const currentQty = stockBtn.getAttribute('data-on-hand');
      const entered = window.prompt('Enter updated current on-hand quantity:', currentQty || '0');
      if (entered === null) return;
      const parsed = Number(entered);
      if (!Number.isInteger(parsed) || parsed < 0) {
        showAlert('On-hand quantity must be a non-negative integer.', true);
        return;
      }
      try {
        const res = await apiRequest(`/api/demand-forecasting/profiles/${profileId}/stock`, {
          method: 'PATCH',
          body: JSON.stringify({ current_on_hand: parsed }),
        });
        showAlert(`Stock updated for ${res.profile.sku}: ${res.profile.current_on_hand} units.`);
        await refreshDashboard();
      } catch (err) {
        showAlert(err.message, true);
      }
    }
  });

  document.getElementById('proposalsBody')?.addEventListener('click', async (evt) => {
    const btn = evt.target.closest('[data-review-id]');
    if (!btn) return;
    const proposalId = btn.getAttribute('data-review-id');
    const decision = btn.getAttribute('data-decision');
    try {
      const updated = await apiRequest(`/api/demand-forecasting/proposals/${proposalId}/review`, {
        method: 'POST',
        body: JSON.stringify({ status: decision }),
      });
      showAlert(`Proposal ${updated.proposal_ref} marked ${updated.status}.`);
      await refreshDashboard();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  document.addEventListener('DOMContentLoaded', refreshDashboard);
})();
