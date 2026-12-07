(function () {
  const API_BASE = '/api/cash-collection';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, isErr) {
    const node = document.getElementById('codBanner');
    if (!node) return;
    node.textContent = msg;
    node.style.color = isErr ? '#b91c1c' : '#15803d';
  }

  async function api(path, opts = {}) {
    const res = await fetch(`${API_BASE}${path}`, {
      ...opts,
      headers: { ...authHeaders(), ...(opts.headers || {}) },
    });
    const body = await res.json();
    if (!res.ok) throw new Error(body.message || body.error || `HTTP ${res.status}`);
    return body.data;
  }

  function render(data) {
    const k = data.kpis || {};
    const set = (id, v) => {
      const el = document.getElementById(id);
      if (el) el.textContent = String(v);
    };
    set('kpiOutstanding', `\u20b9${Number(k.outstanding_cod_inr || 0).toFixed(2)}`);
    set('kpiBlocked', k.blocked_technicians ?? 0);
    set('kpiEntries', k.collected_entries ?? 0);
    set('kpiDiscrepancy', k.discrepancy_batches ?? 0);

    const tbody = document.querySelector('#batchesTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.deposit_batches || []).forEach((b) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${b.batch_ref}</td>
        <td>Tech #${b.technician_id}</td>
        <td>\u20b9${Number(b.expected_inr).toFixed(2)}</td>
        <td>\u20b9${Number(b.deposited_inr).toFixed(2)}</td>
        <td>\u20b9${Number(b.variance_inr).toFixed(2)}</td>
        <td><strong>${b.verified_status}</strong></td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await api('/overview');
      render(data);
    } catch (err) {
      showStatus(`Failed to load COD overview: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const collectForm = document.getElementById('collectForm');
    if (collectForm) {
      collectForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(collectForm);
        try {
          const res = await api('/collect', {
            method: 'POST',
            body: JSON.stringify({
              booking_id: Number(fd.get('booking_id')),
              technician_id: Number(fd.get('technician_id')),
              amount_inr: Number(fd.get('amount_inr')),
            }),
          });
          showStatus(`Logged ${res.entry.receipt_ref}`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }

    const depositForm = document.getElementById('depositForm');
    if (depositForm) {
      depositForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(depositForm);
        try {
          const res = await api('/deposit', {
            method: 'POST',
            body: JSON.stringify({
              technician_id: Number(fd.get('technician_id')),
              deposited_inr: Number(fd.get('deposited_inr')),
              deposit_channel: fd.get('deposit_channel'),
            }),
          });
          showStatus(`Batch ${res.batch.batch_ref}: ${res.batch.verified_status}`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }

    refresh();
  });
})();
