/**
 * FIXCONNECT - Admin Escrow Split Settlements Controller
 */

(function () {
  const esc = (val) => {
    const str = val === null || val === undefined ? '' : String(val);
    return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  };

  async function refreshEscrow() {
    const tbody = document.getElementById('esInstructionsTbody');
    if (!tbody) return;
    try {
      const res = await FCAPI.get('/escrow-settlements/overview');
      const d = res?.data || {};
      document.getElementById('esKpiPending').textContent = d.pending_instructions ?? 0;
      document.getElementById('esKpiBatches').textContent = d.batches_disbursed ?? 0;
      document.getElementById('esKpiHoldbacks').textContent = Number(d.held_reserves_inr || 0).toFixed(2);
      document.getElementById('esKpiRetries').textContent = d.queued_retries ?? 0;

      const list = d.instructions || [];
      tbody.innerHTML = list.length
        ? list.map((i) => `
            <tr>
              <td class="font-monospace fw-bold text-primary">${esc(i.instruction_ref)}</td>
              <td>${esc(i.booking_id)} (Tech #${esc(i.technician_id)})</td>
              <td>INR ${Number(i.gross_collected_inr || 0).toFixed(2)}</td>
              <td>${Number(i.platform_commission_inr || 0).toFixed(2)} / ${Number(i.gst_bucket_inr || 0).toFixed(2)} / ${Number(i.tds_withheld_inr || 0).toFixed(2)}</td>
              <td class="fw-bold text-success">INR ${Number(i.technician_net_payout_inr || 0).toFixed(2)}</td>
              <td><span class="badge bg-primary-subtle text-primary">${esc(i.status)}</span></td>
            </tr>
          `).join('')
        : '<tr><td colspan="6" class="text-center py-4 text-muted">No split instructions recorded yet.</td></tr>';
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="6" class="text-center py-4 text-danger">${esc(err.message || 'Load failed')}</td></tr>`;
    }
  }

  document.addEventListener('DOMContentLoaded', async () => {
    if (!document.getElementById('esInstructionsTbody')) return;
    const auth = await FixConnectApi.auth.requireAuth('ADMIN');
    if (!auth) return;
    await refreshEscrow();

    document.getElementById('esRunBatchBtn')?.addEventListener('click', async () => {
      try {
        await FCAPI.post('/escrow-settlements/batches/run', { settlement_cycle: 'T_PLUS_2' });
        FCUtils.showToast('T+2 settlement batch disbursed', 'success');
        await refreshEscrow();
      } catch (err) {
        FCUtils.showToast(err.message || 'Batch disbursement failed', 'danger');
      }
    });
  });
})();
