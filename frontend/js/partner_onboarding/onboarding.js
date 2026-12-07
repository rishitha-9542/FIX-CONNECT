(function () {
  const API_BASE = '/api/partner-onboarding';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, isErr) {
    const el = document.getElementById('pobBanner');
    if (!el) return;
    el.textContent = msg;
    el.style.color = isErr ? '#b91c1c' : '#15803d';
  }

  async function apiReq(path, opts = {}) {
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
      const n = document.getElementById(id);
      if (n) n.textContent = String(v);
    };
    set('kpiApps', k.total_applications ?? 0);
    set('kpiActive', k.active_partners ?? 0);
    set('kpiBgv', k.bgv_cleared ?? 0);
    set('kpiKits', k.kits_dispatched ?? 0);

    const tbody = document.querySelector('#appsTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.applications || []).forEach((a) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${a.application_ref}</td>
        <td>${a.applicant_name}</td>
        <td>${a.city_code}</td>
        <td>${a.primary_trade}</td>
        <td><strong>${a.stage}</strong></td>
        <td>${a.readiness_score}%</td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await apiReq('/overview');
      render(data);
    } catch (err) {
      showStatus(`Load failed: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const appForm = document.getElementById('appForm');
    if (appForm) {
      appForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(appForm);
        try {
          const created = await apiReq('/applications', {
            method: 'POST',
            body: JSON.stringify({
              applicant_name: fd.get('applicant_name'),
              phone: fd.get('phone'),
              city_code: fd.get('city_code'),
              primary_trade: fd.get('primary_trade'),
              experience_years: Number(fd.get('experience_years')),
            }),
          });
          showStatus(`Registered ${created.application_ref}`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }

    const kycForm = document.getElementById('kycForm');
    if (kycForm) {
      kycForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(kycForm);
        const appId = Number(fd.get('application_id'));
        try {
          const res = await apiReq(`/applications/${appId}/kyc`, {
            method: 'POST',
            body: JSON.stringify({
              doc_type: fd.get('doc_type'),
              masked_number: fd.get('masked_number'),
            }),
          });
          showStatus(`Stage now ${res.application.stage} (${res.application.readiness_score}%)`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }

    refresh();
  });
})();
