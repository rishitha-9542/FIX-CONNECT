(function () {
  const API_BASE = '/api/subscriptions';

  function getAuthHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function setBanner(msg, isError) {
    const banner = document.getElementById('subStatusBanner');
    if (!banner) return;
    banner.textContent = msg;
    banner.style.color = isError ? '#b91c1c' : '#15803d';
  }

  async function apiJson(path, options = {}) {
    const res = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers: { ...getAuthHeaders(), ...(options.headers || {}) },
    });
    const body = await res.json();
    if (!res.ok) {
      throw new Error(body.message || body.error || `HTTP ${res.status}`);
    }
    return body.data;
  }

  function renderOverview(data) {
    const k = data.kpis || {};
    const setText = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.textContent = String(val);
    };
    setText('kpiPlans', k.active_plans ?? 0);
    setText('kpiActiveSubs', k.active_subscriptions ?? 0);
    setText('kpiMrr', `\u20b9${Number(k.estimated_mrr_inr || 0).toFixed(2)}`);
    setText('kpiSavings', `\u20b9${Number(k.member_savings_inr || 0).toFixed(2)}`);

    const tbody = document.querySelector('#subsTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.subscriptions || []).forEach((sub) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${sub.subscription_ref}</td>
        <td>#${sub.customer_id}</td>
        <td>Plan #${sub.plan_id}</td>
        <td><strong>${sub.status}</strong> (stage ${sub.dunning_stage})</td>
        <td>${sub.inspections_used}</td>
        <td>\u20b9${Number(sub.coverage_claimed_inr).toFixed(2)}</td>
        <td>${sub.renewal_date}</td>
        <td>
          <button type="button" data-action="dunning" data-id="${sub.id}">Run Dunning</button>
          <button type="button" data-action="recover" data-id="${sub.id}">Recover</button>
          <button type="button" data-action="cancel" data-id="${sub.id}">Cancel</button>
        </td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refreshOverview() {
    try {
      const data = await apiJson('/overview');
      renderOverview(data);
    } catch (err) {
      setBanner(`Failed to load memberships: ${err.message}`, true);
    }
  }

  function wireHandlers() {
    const planForm = document.getElementById('planForm');
    if (planForm) {
      planForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(planForm);
        try {
          const created = await apiJson('/plans', {
            method: 'POST',
            body: JSON.stringify({
              plan_name: fd.get('plan_name'),
              tier: fd.get('tier'),
              billing_cycle: fd.get('billing_cycle'),
              price_inr: Number(fd.get('price_inr')),
              free_inspections_quota: Number(fd.get('free_inspections_quota')),
              annual_coverage_cap_inr: Number(fd.get('annual_coverage_cap_inr')),
              labor_discount_pct: Number(fd.get('labor_discount_pct')),
            }),
          });
          setBanner(`Published plan ${created.plan_code}`, false);
          await refreshOverview();
        } catch (err) {
          setBanner(err.message, true);
        }
      });
    }

    const enrollForm = document.getElementById('enrollForm');
    if (enrollForm) {
      enrollForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(enrollForm);
        try {
          const sub = await apiJson('/enroll', {
            method: 'POST',
            body: JSON.stringify({
              customer_id: Number(fd.get('customer_id')),
              plan_id: Number(fd.get('plan_id')),
            }),
          });
          setBanner(`Enrolled ${sub.subscription_ref}`, false);
          await refreshOverview();
        } catch (err) {
          setBanner(err.message, true);
        }
      });
    }

    const redeemForm = document.getElementById('redeemForm');
    if (redeemForm) {
      redeemForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(redeemForm);
        const subId = Number(fd.get('subscription_id'));
        try {
          const res = await apiJson(`/${subId}/redeem`, {
            method: 'POST',
            body: JSON.stringify({
              booking_id: Number(fd.get('booking_id')),
              benefit_type: fd.get('benefit_type'),
              base_amount_inr: Number(fd.get('base_amount_inr')),
            }),
          });
          setBanner(`Redeemed \u20b9${res.calculation.discount_inr} discount`, false);
          await refreshOverview();
        } catch (err) {
          setBanner(err.message, true);
        }
      });
    }

    const tbody = document.querySelector('#subsTable tbody');
    if (tbody) {
      tbody.addEventListener('click', async (e) => {
        const btn = e.target.closest('button[data-action]');
        if (!btn) return;
        const id = Number(btn.getAttribute('data-id'));
        const action = btn.getAttribute('data-action');
        const endpoint =
          action === 'dunning'
            ? `/${id}/dunning/trigger`
            : action === 'recover'
              ? `/${id}/recover`
              : `/${id}/cancel`;
        try {
          await apiJson(endpoint, { method: 'POST' });
          setBanner(`Action '${action}' completed for #${id}`, false);
          await refreshOverview();
        } catch (err) {
          setBanner(err.message, true);
        }
      });
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    wireHandlers();
    refreshOverview();
  });
})();
