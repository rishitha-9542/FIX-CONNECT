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

  function showAlert(message, isError = false) {
    const box = document.getElementById('hubAlert');
    if (!box) return;
    box.textContent = message;
    box.className = isError ? 'fc-alert fc-alert-error' : 'fc-alert fc-alert-success';
    box.style.display = 'block';
  }

  function showOneTimeSecret(secretText) {
    const banner = document.getElementById('oneTimeKeyBanner');
    const code = document.getElementById('oneTimeKeyText');
    if (banner && code) {
      code.textContent = secretText;
      banner.style.display = 'block';
    }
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

  async function refreshHub() {
    try {
      const [clientsData, deliveriesData, erpData] = await Promise.all([
        apiRequest('/api/integrations-hub/clients'),
        apiRequest('/api/integrations-hub/deliveries'),
        apiRequest('/api/integrations-hub/erp-sync'),
      ]);
      renderClients(clientsData.clients || []);
      renderDeliveries(deliveriesData.deliveries || []);
      renderErpJobs(erpData.erp_jobs || []);
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  function renderClients(clients) {
    const tbody = document.getElementById('hubClientsBody');
    if (!tbody) return;
    tbody.innerHTML = clients.length
      ? clients
          .map(
            (c) => `
        <tr>
          <td>${escapeHtml(c.client_code)}</td>
          <td>${escapeHtml(c.partner_name)}</td>
          <td>${escapeHtml(c.partner_type)}</td>
          <td><code>${escapeHtml(c.key_prefix)}</code></td>
          <td><span class="fc-badge">${escapeHtml(c.status)}</span></td>
          <td>
            <button type="button" class="fc-btn fc-btn-sm" data-rotate-id="${escapeHtml(c.id)}">Rotate Key</button>
            <button type="button" class="fc-btn fc-btn-sm fc-btn-danger" data-revoke-id="${escapeHtml(c.id)}">Revoke</button>
          </td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="6">No partner clients provisioned.</td></tr>';
  }

  function renderDeliveries(deliveries) {
    const tbody = document.getElementById('hubDeliveriesBody');
    if (!tbody) return;
    tbody.innerHTML = deliveries.length
      ? deliveries
          .map(
            (d) => `
        <tr>
          <td>${escapeHtml(d.delivery_ref)}</td>
          <td>${escapeHtml(d.event_type)}</td>
          <td>${escapeHtml(d.attempt_count)}</td>
          <td>${escapeHtml(d.http_status || '-')}</td>
          <td><span class="fc-badge">${escapeHtml(d.status)}</span></td>
          <td>
            ${
              d.status !== 'DELIVERED'
                ? `<button type="button" class="fc-btn fc-btn-sm" data-retry-id="${escapeHtml(d.id)}">Replay</button>`
                : 'Completed'
            }
          </td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="6">No webhook deliveries logged.</td></tr>';
  }

  function renderErpJobs(jobs) {
    const tbody = document.getElementById('hubErpBody');
    if (!tbody) return;
    tbody.innerHTML = jobs.length
      ? jobs
          .map(
            (j) => `
        <tr>
          <td>${escapeHtml(j.sync_ref)}</td>
          <td>${escapeHtml(j.erp_target)}</td>
          <td>${escapeHtml(j.entity_type)} #${escapeHtml(j.entity_id)}</td>
          <td>${escapeHtml(j.payload_format)}</td>
          <td><span class="fc-badge">${escapeHtml(j.status)}</span></td>
          <td>${escapeHtml(j.external_doc_id || '-')}</td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="6">No ERP sync jobs queued.</td></tr>';
  }

  document.getElementById('partnerClientForm')?.addEventListener('submit', async (evt) => {
    evt.preventDefault();
    try {
      const created = await apiRequest('/api/integrations-hub/clients', {
        method: 'POST',
        body: JSON.stringify({
          partner_name: document.getElementById('partnerName').value.trim(),
          partner_type: document.getElementById('partnerType').value,
          rate_limit_per_min: Number(document.getElementById('rateLimit').value),
          scopes: ['bookings:read', 'invoices:read', 'webhooks:manage'],
        }),
      });
      showOneTimeSecret(created.api_key_once);
      showAlert(`Partner ${created.client_code} provisioned.`);
      await refreshHub();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  document.getElementById('erpSyncForm')?.addEventListener('submit', async (evt) => {
    evt.preventDefault();
    try {
      const taxable = Number(document.getElementById('erpTaxable').value);
      const gstHalf = Number((taxable * 0.09).toFixed(2));
      const job = await apiRequest('/api/integrations-hub/erp-sync', {
        method: 'POST',
        body: JSON.stringify({
          erp_target: document.getElementById('erpTarget').value,
          entity_type: 'INVOICE',
          entity_id: document.getElementById('erpEntityId').value.trim(),
          party_name: document.getElementById('erpPartyName').value.trim(),
          taxable_amount: taxable,
          cgst_amount: gstHalf,
          sgst_amount: gstHalf,
        }),
      });
      showAlert(`ERP sync job ${job.sync_ref} created (${job.payload_format}).`);
      await refreshHub();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  document.getElementById('hubClientsBody')?.addEventListener('click', async (evt) => {
    const rot = evt.target.closest('button[data-rotate-id]');
    if (rot) {
      try {
        const res = await apiRequest(`/api/integrations-hub/clients/${rot.dataset.rotateId}/rotate-key`, { method: 'POST' });
        showOneTimeSecret(res.api_key_once);
        showAlert('Partner key rotated.');
        await refreshHub();
      } catch (err) {
        showAlert(err.message, true);
      }
      return;
    }
    const rev = evt.target.closest('button[data-revoke-id]');
    if (rev) {
      try {
        await apiRequest(`/api/integrations-hub/clients/${rev.dataset.revokeId}/revoke`, { method: 'POST' });
        showAlert('Partner revoked.');
        await refreshHub();
      } catch (err) {
        showAlert(err.message, true);
      }
    }
  });

  document.getElementById('hubDeliveriesBody')?.addEventListener('click', async (evt) => {
    const btn = evt.target.closest('button[data-retry-id]');
    if (!btn) return;
    try {
      await apiRequest(`/api/integrations-hub/deliveries/${btn.dataset.retryId}/retry`, {
        method: 'POST',
        body: JSON.stringify({ force_success: true }),
      });
      showAlert('Webhook replayed cleanly.');
      await refreshHub();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', refreshHub);
  } else {
    refreshHub();
  }
})();
