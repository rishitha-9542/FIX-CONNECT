/**
 * FIXCONNECT - Admin SRE Resilience & Disaster Recovery Controller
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

  async function refreshResilience() {
    const tbody = document.getElementById('drSlosTbody');
    if (!tbody) return;

    try {
      const res = await FCAPI.get('/disaster-recovery/overview');
      const d = res?.data || {};
      document.getElementById('drKpiSlos').textContent = d.total_slos ?? 0;
      document.getElementById('drKpiBreached').textContent = d.breached_slos ?? 0;
      document.getElementById('drKpiOpenCb').textContent = d.open_circuit_breakers ?? 0;
      document.getElementById('drKpiBackups').textContent = d.verified_backups ?? 0;

      const slos = d.slos || [];
      if (!slos.length) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center py-4 text-muted">No SLO definitions registered yet.</td></tr>';
        return;
      }

      tbody.innerHTML = slos.map((s) => `
        <tr>
          <td class="font-monospace fw-bold text-primary">${esc(s.slo_code)}</td>
          <td>${esc(s.service_name)}</td>
          <td>${s.target_availability_pct}%</td>
          <td>${s.burn_rate}x</td>
          <td>${s.error_budget_remaining_pct}%</td>
          <td><span class="badge ${s.status === 'HEALTHY' ? 'bg-success-subtle text-success' : 'bg-danger text-white'}">${esc(s.status)}</span></td>
        </tr>
      `).join('');
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="6" class="text-center py-4 text-danger">${esc(err.message || 'Failed to load SRE overview')}</td></tr>`;
    }
  }

  document.addEventListener('DOMContentLoaded', async () => {
    const tbody = document.getElementById('drSlosTbody');
    if (!tbody) return;
    const auth = await FixConnectApi.auth.requireAuth('ADMIN');
    if (!auth) return;
    await refreshResilience();
  });
})();
