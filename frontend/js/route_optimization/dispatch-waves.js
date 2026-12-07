/**
 * FIXCONNECT - Admin Dispatch Wave & VRP Optimizer Controller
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

  async function refreshWaves() {
    const tbody = document.getElementById('roWavesTbody');
    const select = document.getElementById('roWaveSelect');
    if (!tbody) return;

    try {
      const res = await FCAPI.get('/route-optimization/overview');
      const d = res?.data || {};
      document.getElementById('roKpiWaves').textContent = d.total_waves ?? 0;
      document.getElementById('roKpiStops').textContent = d.total_stops_planned ?? 0;
      document.getElementById('roKpiKm').textContent = Number(d.total_distance_km || 0).toFixed(1);
      document.getElementById('roKpiFuel').textContent = Number(d.total_fuel_budget_inr || 0).toLocaleString('en-IN');

      const waves = d.waves || [];
      if (select) {
        select.innerHTML = waves.length
          ? waves.map((w) => `<option value="${w.id}">${esc(w.wave_code)} (${esc(w.zone_name)})</option>`).join('')
          : '<option value="">Create wave first</option>';
      }

      if (!waves.length) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center py-4 text-muted">No dispatch waves created yet.</td></tr>';
        return;
      }

      tbody.innerHTML = waves.map((w) => `
        <tr>
          <td class="font-monospace fw-bold text-primary">${esc(w.wave_code)}</td>
          <td>${esc(w.service_date)} • ${esc(w.shift_window)}</td>
          <td>${esc(w.zone_name)}</td>
          <td>${Number(w.total_distance_km || 0).toFixed(2)} km</td>
          <td>${Number(w.estimated_drive_min || 0).toFixed(1)} min</td>
          <td>INR ${Number(w.fuel_budget_inr || 0).toFixed(2)}</td>
          <td><span class="badge bg-primary-subtle text-primary">${esc(w.status)}</span></td>
        </tr>
      `).join('');
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="7" class="text-center py-4 text-danger">${esc(err.message || 'Unable to load waves')}</td></tr>`;
    }
  }

  document.addEventListener('DOMContentLoaded', async () => {
    const waveForm = document.getElementById('roCreateWaveForm');
    if (!waveForm) return;
    const auth = await FixConnectApi.auth.requireAuth('ADMIN');
    if (!auth) return;

    await refreshWaves();

    waveForm.addEventListener('submit', async (event) => {
      event.preventDefault();
      try {
        await FCAPI.post('/route-optimization/waves', {
          service_date: document.getElementById('roServiceDate')?.value,
          zone_name: document.getElementById('roZone')?.value.trim(),
          shift_window: document.getElementById('roShift')?.value,
        });
        FCUtils.showToast('Dispatch wave created', 'success');
        await refreshWaves();
      } catch (err) {
        FCUtils.showToast(err.message || 'Failed to create wave', 'danger');
      }
    });

    document.getElementById('roAddStopForm')?.addEventListener('submit', async (event) => {
      event.preventDefault();
      const waveId = document.getElementById('roWaveSelect')?.value;
      if (!waveId) return FCUtils.showToast('Select a wave plan first', 'warning');
      try {
        await FCAPI.post(`/route-optimization/waves/${waveId}/stops`, {
          technician_id: Number(document.getElementById('roTechId')?.value || 1),
          booking_id: document.getElementById('roBookingId')?.value.trim(),
          customer_area: document.getElementById('roArea')?.value.trim(),
          latitude: Number(document.getElementById('roLat')?.value || 16.51),
          longitude: Number(document.getElementById('roLon')?.value || 80.65),
        });
        FCUtils.showToast('Stop added and VRP route optimized', 'success');
        await refreshWaves();
      } catch (err) {
        FCUtils.showToast(err.message || 'Failed to append stop', 'danger');
      }
    });
  });
})();
