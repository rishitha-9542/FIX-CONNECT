/**
 * FIXCONNECT - OEM Part Authenticity & Refrigerant Handling Controller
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

  async function refreshVaultOverview() {
    const tbody = document.getElementById('pwRefLogsTbody');
    if (!tbody) return;

    try {
      const res = await FCAPI.get('/parts-vault/overview');
      const logs = res?.data?.refrigerant_logs || [];
      if (!logs.length) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center py-4 text-muted">No refrigerant logs recorded yet.</td></tr>';
        return;
      }
      tbody.innerHTML = logs.map((r) => `
        <tr>
          <td class="font-monospace fw-bold text-primary">${esc(r.log_ref)}</td>
          <td>${esc(r.booking_id)}</td>
          <td>${esc(r.refrigerant_type)}</td>
          <td>${r.weight_issued_grams}g / ${r.weight_charged_grams}g / ${r.weight_recovered_grams}g</td>
          <td>${r.unaccounted_loss_grams}g</td>
          <td><span class="badge ${r.compliance_status === 'COMPLIANT' ? 'bg-success-subtle text-success' : 'bg-danger text-white'}">${esc(r.compliance_status)}</span></td>
        </tr>
      `).join('');
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="6" class="text-center py-4 text-danger">${esc(err.message || 'Unable to load compliance logs')}</td></tr>`;
    }
  }

  document.addEventListener('DOMContentLoaded', async () => {
    const verifyForm = document.getElementById('pwVerifySealForm');
    if (!verifyForm) return;
    const auth = await FixConnectApi.auth.requireAuth();
    if (!auth) return;

    await refreshVaultOverview();

    verifyForm.addEventListener('submit', async (event) => {
      event.preventDefault();
      try {
        const res = await FCAPI.post('/parts-vault/seals/verify', {
          serial_number: document.getElementById('pwSerialInput')?.value.trim(),
          hmac_signature: document.getElementById('pwSigInput')?.value.trim() || undefined,
        });
        const d = res?.data || {};
        document.getElementById('pwVerifyResult').innerHTML = `
          <strong>Status: ${esc(d.status)}</strong> (${d.verified ? 'Genuine OEM Seal' : 'Attention Required'})
        `;
      } catch (err) {
        FCUtils.showToast(err.message || 'Verification error', 'danger');
      }
    });

    document.getElementById('pwRefLogForm')?.addEventListener('submit', async (event) => {
      event.preventDefault();
      try {
        await FCAPI.post('/parts-vault/refrigerant-logs', {
          technician_id: 1,
          booking_id: document.getElementById('pwBookingId')?.value.trim(),
          cylinder_serial: document.getElementById('pwCylSerial')?.value.trim(),
          refrigerant_type: document.getElementById('pwRefType')?.value,
          weight_issued_grams: Number(document.getElementById('pwIssuedG')?.value || 0),
          weight_charged_grams: Number(document.getElementById('pwChargedG')?.value || 0),
          weight_recovered_grams: Number(document.getElementById('pwRecoveredG')?.value || 0),
        });
        FCUtils.showToast('Refrigerant log persisted', 'success');
        await refreshVaultOverview();
      } catch (err) {
        FCUtils.showToast(err.message || 'Failed to log refrigerant', 'danger');
      }
    });
  });
})();
