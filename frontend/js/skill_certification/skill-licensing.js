/**
 * FIXCONNECT - Technician Skill Licensing UI Controller
 */

(function () {
  const esc = (val) => {
    const str = val === null || val === undefined ? '' : String(val);
    return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  };

  async function loadCertifications() {
    const tbody = document.getElementById('scLicensesTbody');
    if (!tbody) return;
    try {
      const res = await FCAPI.get('/skill-certification/overview');
      const d = res?.data || {};
      document.getElementById('scKpiTracks').textContent = d.total_tracks ?? 0;
      document.getElementById('scKpiActive').textContent = d.active_licenses ?? 0;
      document.getElementById('scKpiRevoked').textContent = d.revoked_licenses ?? 0;

      const rows = d.licenses || [];
      tbody.innerHTML = rows.length
        ? rows.map((l) => `
            <tr>
              <td class="font-monospace fw-bold text-primary">${esc(l.license_number)}</td>
              <td>Tech #${esc(l.technician_id)}</td>
              <td>Track #${esc(l.track_id)}</td>
              <td>${esc(l.practical_score)}%</td>
              <td>${esc(l.expires_date)}</td>
              <td><span class="badge ${l.status === 'ACTIVE' ? 'bg-success-subtle text-success' : 'bg-danger text-white'}">${esc(l.status)}</span></td>
            </tr>
          `).join('')
        : '<tr><td colspan="6" class="text-center py-4 text-muted">No skill licenses issued yet.</td></tr>';
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="6" class="text-center py-4 text-danger">${esc(err.message || 'Load failed')}</td></tr>`;
    }
  }

  document.addEventListener('DOMContentLoaded', async () => {
    if (!document.getElementById('scLicensesTbody')) return;
    const auth = await FixConnectApi.auth.requireAuth();
    if (!auth) return;
    await loadCertifications();
  });
})();
