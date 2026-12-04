(function () {
  const token = sessionStorage.getItem('fixconnect_access_token') || '';
  const API_BASE = '/api/supplier-scorecards';

  function escapeHtml(value) {
    return String(value ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function showAlert(message, isError = false) {
    const box = document.getElementById('scorecardAlert');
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

  function buildSupplierQueryUrl() {
    const params = new URLSearchParams();
    const tier = document.getElementById('supplierTierFilter')?.value || '';
    const q = document.getElementById('supplierSearchInput')?.value.trim() || '';
    if (tier) params.set('tier', tier);
    if (q) params.set('q', q);
    const qs = params.toString();
    return `${API_BASE}/suppliers${qs ? `?${qs}` : ''}`;
  }

  async function refreshWorkbench() {
    try {
      const [summary, supData, capaData] = await Promise.all([
        apiRequest(`${API_BASE}/summary`),
        apiRequest(buildSupplierQueryUrl()),
        apiRequest(`${API_BASE}/capa`),
      ]);
      renderSummary(summary);
      renderSuppliers(supData.suppliers || []);
      populateSupplierSelects(supData.suppliers || []);
      renderCapas(capaData.capa_actions || []);
    } catch (err) {
      showAlert(err.message, true);
    }
  }

  function renderSummary(summary) {
    const setText = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.textContent = String(val);
    };
    setText('kpiTotalSuppliers', summary.total_suppliers ?? 0);
    setText('kpiKycVerified', summary.kyc_verified_count ?? 0);
    setText('kpiAvgScore', Number(summary.avg_composite_score ?? 0).toFixed(2));
    setText('kpiOpenCapas', summary.open_capa_count ?? 0);
  }

  function populateSupplierSelects(suppliers) {
    const options = suppliers.length
      ? suppliers
          .map(
            (s) =>
              `<option value="${escapeHtml(s.id)}">${escapeHtml(s.supplier_code)} - ${escapeHtml(s.legal_name)} (${escapeHtml(s.tier)})</option>`
          )
          .join('')
      : '<option value="">No suppliers onboarded</option>';

    ['metricSupplierId', 'capaSupplierId'].forEach((id) => {
      const sel = document.getElementById(id);
      if (sel) {
        const prev = sel.value;
        sel.innerHTML = options;
        if (prev && suppliers.some((s) => String(s.id) === prev)) {
          sel.value = prev;
        }
      }
    });
  }

  function renderSuppliers(suppliers) {
    const tbody = document.getElementById('suppliersBody');
    if (!tbody) return;
    tbody.innerHTML = suppliers.length
      ? suppliers
          .map((s) => {
            const scoreLabel =
              s.latest_score !== null && s.latest_score !== undefined
                ? `${Number(s.latest_score).toFixed(2)} (${escapeHtml(s.latest_grade)})`
                : 'No Metrics';
            const kycBtn = !s.kyc_verified
              ? `<button type="button" class="fc-btn fc-btn-sm" data-verify-kyc="${escapeHtml(s.id)}">Verify KYC</button>`
              : '';
            const tierActionBtn =
              s.tier === 'BLACKLISTED'
                ? `<button type="button" class="fc-btn fc-btn-sm" data-reinstate-sup="${escapeHtml(s.id)}">Reinstate</button>`
                : `<button type="button" class="fc-btn fc-btn-sm" data-blacklist-sup="${escapeHtml(s.id)}">Blacklist</button>`;

            return `
        <tr>
          <td>
            <strong>${escapeHtml(s.supplier_code)}</strong><br />
            <small>${escapeHtml(s.legal_name)}</small>
          </td>
          <td>
            <code>${escapeHtml(s.gstin)}</code><br />
            <small>${escapeHtml(s.msme_udyam_ref || 'No Udyam Ref')}</small>
          </td>
          <td>${s.kyc_verified ? '<span class="fc-badge">VERIFIED</span>' : '<span class="fc-badge">PENDING</span>'}</td>
          <td><span class="fc-badge">${escapeHtml(s.tier)}</span></td>
          <td>${scoreLabel}</td>
          <td>${escapeHtml(s.open_capa_count ?? 0)}</td>
          <td style="display:flex;gap:6px;flex-wrap:wrap;">
            <button type="button" class="fc-btn fc-btn-sm" data-inspect-sup="${escapeHtml(s.id)}">History</button>
            ${kycBtn}
            ${tierActionBtn}
          </td>
        </tr>`;
          })
          .join('')
      : '<tr><td colspan="7">No suppliers match the current filter.</td></tr>';
  }

  function renderSupplierMetrics(detail) {
    const hdr = document.getElementById('selectedSupplierHeader');
    const tbody = document.getElementById('supplierMetricsBody');
    if (hdr) {
      hdr.textContent = `${detail.supplier_code} — ${detail.legal_name} (Tier: ${detail.tier})`;
    }
    if (!tbody) return;
    const metrics = detail.metrics || [];
    tbody.innerHTML = metrics.length
      ? metrics
          .map(
            (m) => `
        <tr>
          <td>${escapeHtml(m.period_month)}</td>
          <td>${Number(m.otd_pct).toFixed(2)}%</td>
          <td>${Number(m.defect_ppm).toFixed(0)}</td>
          <td><strong>${Number(m.composite_score).toFixed(2)}</strong></td>
          <td><span class="fc-badge">${escapeHtml(m.rating_grade)}</span></td>
        </tr>`
          )
          .join('')
      : '<tr><td colspan="5">No monthly scorecards recorded for this supplier.</td></tr>';
  }

  function renderCapas(capas) {
    const tbody = document.getElementById('capaBody');
    if (!tbody) return;
    tbody.innerHTML = capas.length
      ? capas
          .map((c) => {
            const closeBtn =
              c.status !== 'VERIFIED_CLOSED'
                ? `<button type="button" class="fc-btn fc-btn-sm" data-close-capa="${escapeHtml(c.id)}">Verify &amp; Close</button>`
                : 'Closed';
            const escalateBtn =
              c.status === 'OPEN' || c.status === 'SUBMITTED'
                ? `<button type="button" class="fc-btn fc-btn-sm" data-escalate-capa="${escapeHtml(c.id)}">Escalate</button>`
                : '';

            return `
        <tr>
          <td>${escapeHtml(c.capa_ref)}</td>
          <td>${escapeHtml(c.supplier_name || c.supplier_id)}</td>
          <td>${escapeHtml(c.trigger_reason)}</td>
          <td>${escapeHtml(c.target_date)}</td>
          <td><span class="fc-badge">${escapeHtml(c.status)}</span></td>
          <td style="display:flex;gap:6px;flex-wrap:wrap;">
            ${escalateBtn}
            ${closeBtn}
          </td>
        </tr>`;
          })
          .join('')
      : '<tr><td colspan="6">No CAPA actions issued yet.</td></tr>';
  }

  document.getElementById('createSupplierForm')?.addEventListener('submit', async (evt) => {
    evt.preventDefault();
    try {
      const sup = await apiRequest(`${API_BASE}/suppliers`, {
        method: 'POST',
        body: JSON.stringify({
          legal_name: document.getElementById('supLegalName').value.trim(),
          gstin: document.getElementById('supGstin').value.trim(),
          pan_number: document.getElementById('supPan').value.trim() || null,
          msme_udyam_ref: document.getElementById('supUdyam').value.trim() || null,
          tier: document.getElementById('supTier').value,
          credit_days: Number(document.getElementById('supCreditDays').value),
        }),
      });
      showAlert(`Supplier ${sup.supplier_code} (${sup.legal_name}) onboarded.`);
      evt.target.reset();
      await refreshWorkbench();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  document.getElementById('recordMetricForm')?.addEventListener('submit', async (evt) => {
    evt.preventDefault();
    const supplierId = Number(document.getElementById('metricSupplierId').value);
    if (!supplierId) {
      showAlert('Please onboard and select a supplier first.', true);
      return;
    }
    try {
      const res = await apiRequest(`${API_BASE}/suppliers/${supplierId}/metrics`, {
        method: 'POST',
        body: JSON.stringify({
          period_month: document.getElementById('metricPeriod').value.trim(),
          total_orders: Number(document.getElementById('metricTotalOrders').value),
          on_time_orders: Number(document.getElementById('metricOnTimeOrders').value),
          units_supplied: Number(document.getElementById('metricUnitsSupplied').value),
          defective_units: Number(document.getElementById('metricDefectiveUnits').value),
          invoice_accuracy_pct: Number(document.getElementById('metricInvoiceAcc').value),
          lead_time_avg_days: Number(document.getElementById('metricLeadDays').value),
        }),
      });
      const downgradeNote = res.tier_transition?.downgraded
        ? ` | Tier auto-updated to ${res.tier_transition.new_tier}`
        : '';
      showAlert(
        `Recorded ${res.metric.period_month}: Score ${Number(res.metric.composite_score).toFixed(2)} (${res.metric.rating_grade})${downgradeNote}`
      );
      const detail = await apiRequest(`${API_BASE}/suppliers/${supplierId}`);
      renderSupplierMetrics(detail);
      await refreshWorkbench();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  document.getElementById('issueCapaForm')?.addEventListener('submit', async (evt) => {
    evt.preventDefault();
    const supplierId = Number(document.getElementById('capaSupplierId').value);
    if (!supplierId) {
      showAlert('Please select a supplier for CAPA issuance.', true);
      return;
    }
    try {
      const capa = await apiRequest(`${API_BASE}/suppliers/${supplierId}/capa`, {
        method: 'POST',
        body: JSON.stringify({
          target_date: document.getElementById('capaTargetDate').value,
          trigger_reason: document.getElementById('capaReason').value.trim(),
          corrective_plan: document.getElementById('capaPlan').value.trim() || null,
        }),
      });
      showAlert(`CAPA ${capa.capa_ref} issued.`);
      evt.target.reset();
      await refreshWorkbench();
    } catch (err) {
      showAlert(err.message, true);
    }
  });

  document.getElementById('suppliersBody')?.addEventListener('click', async (evt) => {
    const inspectBtn = evt.target.closest('button[data-inspect-sup]');
    if (inspectBtn) {
      try {
        const detail = await apiRequest(`${API_BASE}/suppliers/${Number(inspectBtn.dataset.inspectSup)}`);
        renderSupplierMetrics(detail);
      } catch (err) {
        showAlert(err.message, true);
      }
      return;
    }

    const kycBtn = evt.target.closest('button[data-verify-kyc]');
    if (kycBtn) {
      try {
        const sup = await apiRequest(`${API_BASE}/suppliers/${Number(kycBtn.dataset.verifyKyc)}/verify-kyc`, {
          method: 'POST',
          body: JSON.stringify({ kyc_verified: true }),
        });
        showAlert(`KYC verified for ${sup.supplier_code}.`);
        await refreshWorkbench();
      } catch (err) {
        showAlert(err.message, true);
      }
      return;
    }

    const blacklistBtn = evt.target.closest('button[data-blacklist-sup]');
    if (blacklistBtn) {
      const reason = window.prompt('Enter blacklist reason (min 5 chars):', 'Repeated quality and delivery SLA breaches');
      if (!reason) return;
      try {
        const sup = await apiRequest(`${API_BASE}/suppliers/${Number(blacklistBtn.dataset.blacklistSup)}/blacklist`, {
          method: 'POST',
          body: JSON.stringify({ reason }),
        });
        showAlert(`Supplier ${sup.supplier_code} blacklisted.`);
        await refreshWorkbench();
      } catch (err) {
        showAlert(err.message, true);
      }
      return;
    }

    const reinstateBtn = evt.target.closest('button[data-reinstate-sup]');
    if (reinstateBtn) {
      try {
        const sup = await apiRequest(`${API_BASE}/suppliers/${Number(reinstateBtn.dataset.reinstateSup)}/reinstate`, {
          method: 'POST',
          body: JSON.stringify({ tier: 'PROBATION' }),
        });
        showAlert(`Supplier ${sup.supplier_code} reinstated to ${sup.tier}.`);
        await refreshWorkbench();
      } catch (err) {
        showAlert(err.message, true);
      }
    }
  });

  document.getElementById('capaBody')?.addEventListener('click', async (evt) => {
    const closeBtn = evt.target.closest('button[data-close-capa]');
    if (closeBtn) {
      try {
        const capa = await apiRequest(`${API_BASE}/capa/${Number(closeBtn.dataset.closeCapa)}/close`, {
          method: 'POST',
          body: JSON.stringify({}),
        });
        showAlert(`CAPA ${capa.capa_ref} verified & closed.`);
        await refreshWorkbench();
      } catch (err) {
        showAlert(err.message, true);
      }
      return;
    }

    const escBtn = evt.target.closest('button[data-escalate-capa]');
    if (escBtn) {
      try {
        const capa = await apiRequest(`${API_BASE}/capa/${Number(escBtn.dataset.escalateCapa)}`, {
          method: 'PATCH',
          body: JSON.stringify({ status: 'ESCALATED' }),
        });
        showAlert(`CAPA ${capa.capa_ref} escalated.`);
        await refreshWorkbench();
      } catch (err) {
        showAlert(err.message, true);
      }
    }
  });

  document.getElementById('refreshSuppliersBtn')?.addEventListener('click', refreshWorkbench);
  document.getElementById('supplierTierFilter')?.addEventListener('change', refreshWorkbench);

  refreshWorkbench();
})();
