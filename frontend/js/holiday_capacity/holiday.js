(function () {
  const API_BASE = '/api/holiday-capacity';

  function authHeaders() {
    const token = localStorage.getItem('fc_access_token') || '';
    return {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };
  }

  function showStatus(msg, err) {
    const el = document.getElementById('hcapBanner');
    if (!el) return;
    el.textContent = msg;
    el.style.color = err ? '#b91c1c' : '#15803d';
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
      const node = document.getElementById(id);
      if (node) node.textContent = String(v);
    };
    set('kpiEvents', k.holiday_events ?? 0);
    set('kpiBlackouts', k.blackout_events ?? 0);
    set('kpiStandby', k.confirmed_standby_techs ?? 0);
    set('kpiBooked', k.booked_holiday_slots ?? 0);

    const tbody = document.querySelector('#eventsTable tbody');
    if (!tbody) return;
    tbody.innerHTML = '';
    (data.events || []).forEach((ev) => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${ev.event_code}</td>
        <td>${ev.event_name}</td>
        <td>${ev.city_code}</td>
        <td>${ev.event_date}</td>
        <td>${ev.demand_factor}x</td>
        <td>\u20b9${Number(ev.overtime_bonus_inr).toFixed(2)}</td>
      `;
      tbody.appendChild(tr);
    });
  }

  async function refresh() {
    try {
      const data = await api('/overview');
      render(data);
    } catch (err) {
      showStatus(`Failed to load holiday calendar: ${err.message}`, true);
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('eventForm');
    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        try {
          const ev = await api('/events', {
            method: 'POST',
            body: JSON.stringify({
              event_name: fd.get('event_name'),
              city_code: fd.get('city_code'),
              event_date: fd.get('event_date'),
              demand_factor: Number(fd.get('demand_factor')),
              overtime_bonus_inr: Number(fd.get('overtime_bonus_inr')),
            }),
          });
          showStatus(`Published ${ev.event_code}`, false);
          await refresh();
        } catch (err) {
          showStatus(err.message, true);
        }
      });
    }
    refresh();
  });
})();
