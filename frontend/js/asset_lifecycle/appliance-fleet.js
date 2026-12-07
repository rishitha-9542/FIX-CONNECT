/**
 * FIXCONNECT - Appliance Fleet Lifecycle & BER Advisor UI Controller
 */

(function () {
  const esc = (val) => {
    const str = val === null || val === undefined ? '' : String(val);
    return str
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  };

  async function refreshFleetDashboard() {
    const tbody = document.getElementById('alAssetsTbody');
    const select = document.getElementById('alActionAssetSelect');
    if (!tbody) return;

    try {
      const ovRes = await FCAPI.get('/asset-lifecycle/overview');
      const ov = ovRes?.data || {};
      document.getElementById('alKpiTotal').textContent = ov.total_assets ?? 0;
      document.getElementById('alKpiHealth').textContent = ov.avg_health_score ?? 100;
      document.getElementById('alKpiBookVal').textContent = Number(ov.total_book_value_inr || 0).toLocaleString('en-IN');
      document.getElementById('alKpiPm').textContent = ov.pending_pm_tasks ?? 0;

      const listRes = await FCAPI.get('/asset-lifecycle/assets');
      const assets = listRes?.data?.assets || [];

      if (select) {
        select.innerHTML = assets.length
          ? assets.map((a) => `<option value="${a.id}">${esc(a.asset_code)} - ${esc(a.brand)} ${esc(a.model_number)}</option>`).join('')
          : '<option value="">No registered appliance yet</option>';
      }

      if (!assets.length) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center py-4 text-muted">No appliances registered yet. Add one above.</td></tr>';
        return;
      }

      tbody.innerHTML = assets.map((a) => `
        <tr>
          <td class="font-monospace fw-bold text-primary">${esc(a.asset_code)}</td>
          <td><strong>${esc(a.brand)} ${esc(a.model_number)}</strong><div class="small text-muted">${esc(a.category)}</div></td>
          <td>${esc(a.purchase_date)}</td>
          <td>INR ${Number(a.depreciation?.declining_book_value_inr || 0).toFixed(2)}</td>
          <td><span class="badge ${a.health_score >= 75 ? 'bg-success-subtle text-success' : 'bg-warning-subtle text-warning'}">${esc(a.health_score)}/100</span></td>
          <td><span class="badge bg-primary-subtle text-primary">${esc(a.status)}</span></td>
        </tr>
      `).join('');
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="6" class="text-center py-4 text-danger">${esc(err.message || 'Unable to load fleet')}</td></tr>`;
    }
  }

  document.addEventListener('DOMContentLoaded', async () => {
    const form = document.getElementById('alRegisterAssetForm');
    if (!form) return;

    const auth = await FixConnectApi.auth.requireAuth();
    if (!auth) return;

    await refreshFleetDashboard();

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const payload = {
        category: document.getElementById('alCategory')?.value,
        brand: document.getElementById('alBrand')?.value.trim(),
        model_number: document.getElementById('alModel')?.value.trim(),
        purchase_date: document.getElementById('alPurchaseDate')?.value,
        purchase_price_inr: Number(document.getElementById('alPrice')?.value || 0),
      };
      try {
        await FCAPI.post('/asset-lifecycle/assets', payload);
        FCUtils.showToast('Appliance registered and baseline PM scheduled', 'success');
        form.reset();
        await refreshFleetDashboard();
      } catch (err) {
        FCUtils.showToast(err.message || 'Registration failed', 'danger');
      }
    });

    document.getElementById('alLogErrorBtn')?.addEventListener('click', async () => {
      const assetId = document.getElementById('alActionAssetSelect')?.value;
      const code = document.getElementById('alErrorCodeInput')?.value.trim();
      if (!assetId || !code) return FCUtils.showToast('Select appliance and enter fault code', 'warning');
      try {
        const res = await FCAPI.post(`/asset-lifecycle/assets/${assetId}/telemetry`, { error_code: code });
        const d = res?.data?.telemetry || {};
        document.getElementById('alAdvisorResultBox').innerHTML = `
          <strong>Fault ${esc(d.error_code)} (${esc(d.severity)}):</strong> ${esc(d.diagnostic_summary)}
          <div class="mt-1 text-primary">Estimated Repair Cost: INR ${Number(d.estimated_repair_cost_inr || 0).toFixed(2)}</div>
        `;
        await refreshFleetDashboard();
      } catch (err) {
        FCUtils.showToast(err.message || 'Telemetry decode failed', 'danger');
      }
    });

    document.getElementById('alRunBerBtn')?.addEventListener('click', async () => {
      const assetId = document.getElementById('alActionAssetSelect')?.value;
      if (!assetId) return FCUtils.showToast('Select appliance first', 'warning');
      const payload = {
        proposed_repair_cost_inr: Number(document.getElementById('alRepairQuote')?.value || 0),
        replacement_price_inr: Number(document.getElementById('alReplPrice')?.value || 0),
      };
      try {
        const res = await FCAPI.post(`/asset-lifecycle/assets/${assetId}/evaluate`, payload);
        const ev = res?.data || {};
        document.getElementById('alAdvisorResultBox').innerHTML = `
          <strong>${esc(ev.recommendation)}</strong> (BER ${(Number(ev.ber_ratio || 0) * 100).toFixed(1)}%): ${esc(ev.rationale)}
        `;
      } catch (err) {
        FCUtils.showToast(err.message || 'BER evaluation failed', 'danger');
      }
    });
  });
})();
