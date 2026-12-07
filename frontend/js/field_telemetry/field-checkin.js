/**
 * FIXCONNECT - Technician Field Geo-Fence Check-In & Safety Console
 * Wired exclusively to /api/field-telemetry via FixConnectApi (api.js) & FCUtils (utils.js).
 */
(function () {
  'use strict';

  const state = {
    auth: null,
    activeBookings: [],
    zones: [],
    currentBookingId: '',
  };

  function esc(value) {
    return String(value ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function showAlert(message, variant = 'info') {
    const banner = document.getElementById('ftAlertBanner');
    if (banner) {
      banner.className = `alert alert-${variant} mb-4`;
      banner.textContent = message;
      banner.classList.remove('d-none');
    }
    if (window.FCUtils && typeof window.FCUtils.showToast === 'function') {
      const toastType = variant === 'danger' ? 'danger' : variant === 'success' ? 'success' : variant === 'warning' ? 'warning' : 'info';
      window.FCUtils.showToast(esc(message), toastType);
    }
  }

  function syncBookingInputs(bookingId) {
    const cleaned = String(bookingId || '').trim();
    state.currentBookingId = cleaned;
    const bidInput = document.getElementById('ftBookingIdInput');
    const safBidInput = document.getElementById('ftSafetyBookingId');
    if (bidInput && bidInput.value !== cleaned) bidInput.value = cleaned;
    if (safBidInput && safBidInput.value !== cleaned) safBidInput.value = cleaned;

    const match = state.activeBookings.find((b) => String(b.id) === cleaned);
    if (match) {
      const tLat = document.getElementById('ftTargetLatInput');
      const tLon = document.getElementById('ftTargetLonInput');
      if (tLat && match.customer_lat != null) tLat.value = Number(match.customer_lat).toFixed(6);
      if (tLon && match.customer_lon != null) tLon.value = Number(match.customer_lon).toFixed(6);
      const catSel = document.getElementById('ftApplianceCatInput');
      if (catSel && match.device_category) {
        const normCat = String(match.device_category).toUpperCase().replace(/\s+/g, '_');
        const opt = Array.from(catSel.options).find((o) => o.value === normCat);
        if (opt) catSel.value = opt.value;
      }
    }
  }

  function renderTelemetryKpis(liveData) {
    const stageBadge = document.getElementById('ftCurrentStageBadge');
    const safetyBadge = document.getElementById('ftSafetyGateBadge');
    const distEl = document.getElementById('ftKpiDistance');
    const bearingEl = document.getElementById('ftKpiBearing');
    const etaEl = document.getElementById('ftKpiEta');
    const driftEl = document.getElementById('ftKpiDrift');
    const riskEl = document.getElementById('ftKpiRiskLevel');
    const riskScoreEl = document.getElementById('ftKpiRiskScore');
    const geoEl = document.getElementById('ftKpiGeofence');
    const anomalyEl = document.getElementById('ftKpiAnomaly');

    const latestPing = liveData?.latest_ping || null;
    const latestEta = liveData?.latest_eta_forecast || null;
    const safetyCleared = Boolean(liveData?.safety_cleared);

    if (stageBadge) {
      stageBadge.textContent = `Stage: ${liveData?.current_stage || 'IDLE'}`;
      stageBadge.className = liveData?.current_stage ? 'badge bg-primary p-2 px-3' : 'badge bg-secondary p-2 px-3';
    }
    if (safetyBadge) {
      safetyBadge.textContent = safetyCleared ? 'Safety Gate: CLEARED' : 'Safety Gate: BLOCKED / PENDING';
      safetyBadge.className = safetyCleared ? 'badge bg-success p-2 px-3' : 'badge bg-warning text-dark p-2 px-3';
    }

    if (latestPing) {
      if (distEl) distEl.textContent = `${Number(latestPing.distance_to_target_km).toFixed(2)} km`;
      if (bearingEl) bearingEl.textContent = `Bearing: ${Number(latestPing.bearing_degrees).toFixed(1)}°`;
      if (geoEl) {
        geoEl.textContent = latestPing.geofence_entered
          ? `Inside ${latestPing.zone_code || 'Zone'}`
          : 'Outside Zone';
      }
      if (anomalyEl) {
        anomalyEl.textContent = latestPing.route_deviation_detected
          ? `Alert: ${latestPing.deviation_reason || 'Route deviation'}`
          : 'Route: Normal';
      }
    } else {
      if (distEl) distEl.textContent = '-- km';
      if (bearingEl) bearingEl.textContent = 'Bearing: --';
      if (geoEl) geoEl.textContent = 'Outside';
      if (anomalyEl) anomalyEl.textContent = 'Route: Normal';
    }

    if (latestEta) {
      if (etaEl) etaEl.textContent = `${latestEta.projected_eta_minutes} min`;
      if (driftEl) {
        const sign = latestEta.eta_drift_minutes > 0 ? '+' : '';
        driftEl.textContent = `Base ${latestEta.baseline_eta_minutes}m | Drift ${sign}${latestEta.eta_drift_minutes}m (${latestEta.traffic_band})`;
      }
      if (riskEl) riskEl.textContent = latestEta.sla_risk_level;
      if (riskScoreEl) {
        riskScoreEl.textContent = `Score: ${Number(latestEta.sla_risk_score).toFixed(1)} / 100${latestEta.breach_predicted ? ' (BREACH RISK)' : ''}`;
      }
    } else {
      if (etaEl) etaEl.textContent = '-- min';
      if (driftEl) driftEl.textContent = 'Baseline vs Drift: --';
      if (riskEl) riskEl.textContent = '--';
      if (riskScoreEl) riskScoreEl.textContent = 'Score: -- / 100';
    }
  }

  function renderPingsTable(pings) {
    const tbody = document.getElementById('ftPingsTableBody');
    if (!tbody) return;
    if (!pings || !pings.length) {
      tbody.innerHTML = '<tr><td colspan="5" class="text-muted text-center py-3">No telemetry pings recorded yet.</td></tr>';
      return;
    }
    tbody.innerHTML = pings
      .map((p) => {
        const geoBadge = p.geofence_entered
          ? `<span class="badge bg-success">${esc(p.zone_code || 'IN ZONE')}</span>`
          : '<span class="badge bg-light text-dark border">TRANSIT</span>';
        const devBadge = p.route_deviation_detected
          ? '<span class="badge bg-danger ms-1">DEVIATION</span>'
          : '';
        const timeStr = p.recorded_at ? String(p.recorded_at).slice(11, 19) : '-';
        return `
          <tr>
            <td><strong>${esc(p.booking_id)}</strong><div class="small text-muted">${esc(p.ping_ref)}</div></td>
            <td><span class="badge bg-primary">${esc(p.checkin_stage)}</span></td>
            <td>${esc(Number(p.distance_to_target_km).toFixed(2))} km<div class="small text-muted">${esc(p.zone_name || 'Open corridor')}</div></td>
            <td>${geoBadge}${devBadge}</td>
            <td class="small text-muted">${esc(timeStr)}</td>
          </tr>`;
      })
      .join('');
  }

  function renderChecklistsTable(checklists) {
    const tbody = document.getElementById('ftSafetyTableBody');
    if (!tbody) return;
    if (!checklists || !checklists.length) {
      tbody.innerHTML = '<tr><td colspan="5" class="text-muted text-center py-3">No safety checklists submitted yet.</td></tr>';
      return;
    }
    tbody.innerHTML = checklists
      .map((c) => {
        const badgeCls = c.passed ? 'bg-success' : 'bg-danger';
        const issues = (c.failure_reasons && c.failure_reasons.length)
          ? c.failure_reasons.join('; ')
          : (c.technician_notes || 'All electrical & PPE gates passed');
        return `
          <tr>
            <td><strong>${esc(c.booking_id)}</strong><div class="small text-muted">${esc(c.checklist_ref)}</div></td>
            <td class="small">${esc(c.line_voltage_v)}V / N-E ${esc(c.neutral_earth_voltage_v)}V<div>${esc(c.earthing_status)}</div></td>
            <td class="fw-bold">${esc(c.safety_score_pct)}%</td>
            <td><span class="badge ${badgeCls}">${esc(c.status)}</span></td>
            <td class="small text-muted">${esc(issues)}</td>
          </tr>`;
      })
      .join('');
  }

  function renderZones(zones) {
    state.zones = zones || [];
    const zoneSelect = document.getElementById('ftZoneSelect');
    if (zoneSelect) {
      const currentVal = zoneSelect.value;
      zoneSelect.innerHTML = '<option value="">Auto-Detect Active Zone</option>' +
        state.zones
          .map((z) => `<option value="${esc(z.id)}">${esc(z.zone_code)} - ${esc(z.zone_name)} (${esc(z.radius_meters)}m)</option>`)
          .join('');
      if (currentVal) zoneSelect.value = currentVal;
    }

    const tbody = document.getElementById('ftZonesTableBody');
    if (!tbody) return;
    if (!state.zones.length) {
      tbody.innerHTML = '<tr><td colspan="6" class="text-muted text-center py-3">No active geo-fence zones configured.</td></tr>';
      return;
    }
    tbody.innerHTML = state.zones
      .map((z) => `
        <tr>
          <td><strong>${esc(z.zone_code)}</strong></td>
          <td>${esc(z.zone_name)} <span class="text-muted small">(${esc(z.city)})</span></td>
          <td class="small font-monospace">${esc(Number(z.center_lat).toFixed(4))}, ${esc(Number(z.center_lon).toFixed(4))}</td>
          <td>${esc(z.radius_meters)} m</td>
          <td>${esc(z.sla_arrival_minutes)} min</td>
          <td><span class="badge bg-info text-dark">${esc(z.default_traffic_band)}</span></td>
        </tr>`)
      .join('');
  }

  function renderBookingsSelect(bookings) {
    state.activeBookings = bookings || [];
    const sel = document.getElementById('ftBookingSelect');
    if (!sel) return;
    sel.innerHTML = '<option value="">-- Select Active Booking or Type Below --</option>' +
      state.activeBookings
        .map((b) => `<option value="${esc(b.id)}">${esc(b.id)} - ${esc(b.customer_name || 'Customer')} (${esc(b.customer_area || b.status)})</option>`)
        .join('');

    if (!state.currentBookingId && state.activeBookings.length > 0) {
      sel.value = state.activeBookings[0].id;
      syncBookingInputs(state.activeBookings[0].id);
    }
  }

  async function loadBookingTelemetry(bookingId) {
    const cleaned = String(bookingId || '').trim();
    if (!cleaned) return;
    try {
      const res = await window.FixConnectApi.get(`/field-telemetry/bookings/${encodeURIComponent(cleaned)}/live`);
      if (res && res.data) {
        renderTelemetryKpis(res.data);
      }
    } catch (err) {
      showAlert(err.message || 'Failed to load live booking telemetry', 'warning');
    }
  }

  async function refreshSnapshot() {
    try {
      const res = await window.FixConnectApi.get('/field-telemetry/technician/my-telemetry');
      const data = res?.data || {};
      renderBookingsSelect(data.active_bookings || []);
      renderPingsTable(data.recent_pings || []);
      renderChecklistsTable(data.recent_safety_checklists || []);
      renderZones(data.active_zones || []);

      if (state.currentBookingId) {
        await loadBookingTelemetry(state.currentBookingId);
      }
    } catch (err) {
      showAlert(err.message || 'Unable to load field telemetry snapshot', 'danger');
    }
  }

  async function handlePingSubmit(event) {
    event.preventDefault();
    const bookingId = document.getElementById('ftBookingIdInput').value.trim();
    syncBookingInputs(bookingId);

    const payload = {
      booking_id: bookingId,
      checkin_stage: document.getElementById('ftStageSelect').value,
      latitude: Number(document.getElementById('ftCurrLatInput').value),
      longitude: Number(document.getElementById('ftCurrLonInput').value),
      speed_kmh: Number(document.getElementById('ftSpeedInput').value || 0),
      accuracy_meters: Number(document.getElementById('ftAccuracyInput').value || 15),
      notes: document.getElementById('ftPingNotesInput').value.trim() || undefined,
    };

    const tLat = document.getElementById('ftTargetLatInput').value.trim();
    const tLon = document.getElementById('ftTargetLonInput').value.trim();
    if (tLat !== '' && tLon !== '') {
      payload.target_lat = Number(tLat);
      payload.target_lon = Number(tLon);
    }

    const trafficBand = document.getElementById('ftTrafficBandSelect').value;
    if (trafficBand) payload.traffic_band = trafficBand;

    const zoneOverride = document.getElementById('ftZoneSelect').value;
    if (zoneOverride) payload.zone_id = Number(zoneOverride);

    try {
      const res = await window.FixConnectApi.post('/field-telemetry/checkin/ping', payload);
      const data = res?.data || {};
      const geoMsg = data.geofence?.entered
        ? `Geo-fence entered (${data.geofence.matched_zone?.zone_code || 'zone'}). `
        : '';
      const etaMsg = data.eta_forecast
        ? `Projected ETA: ${data.eta_forecast.projected_eta_minutes}m (Drift ${data.eta_forecast.eta_drift_minutes}m).`
        : '';
      showAlert(`Ping recorded (${data.ping?.checkin_stage || ''}). ${geoMsg}${etaMsg}`, 'success');
      await refreshSnapshot();
    } catch (err) {
      showAlert(err.message || 'Failed to record check-in ping', 'danger');
    }
  }

  async function handleRecomputeEta() {
    const bookingId = document.getElementById('ftBookingIdInput').value.trim();
    if (!bookingId) {
      showAlert('Enter a Booking ID before recomputing ETA drift.', 'warning');
      return;
    }
    const body = {};
    const trafficBand = document.getElementById('ftTrafficBandSelect').value;
    if (trafficBand) body.traffic_band = trafficBand;
    const latRaw = document.getElementById('ftCurrLatInput').value.trim();
    const lonRaw = document.getElementById('ftCurrLonInput').value.trim();
    if (latRaw !== '' && lonRaw !== '') {
      body.latitude = Number(latRaw);
      body.longitude = Number(lonRaw);
    }

    try {
      const res = await window.FixConnectApi.post(
        `/field-telemetry/bookings/${encodeURIComponent(bookingId)}/eta-recompute`,
        body
      );
      const f = res?.data || {};
      showAlert(
        `ETA recomputed (${f.traffic_band}): ${f.projected_eta_minutes} min, SLA Risk ${f.sla_risk_level} (${f.sla_risk_score}).`,
        f.breach_predicted ? 'warning' : 'success'
      );
      await loadBookingTelemetry(bookingId);
    } catch (err) {
      showAlert(err.message || 'ETA recompute failed', 'danger');
    }
  }

  async function handleSafetySubmit(event) {
    event.preventDefault();
    const bookingId = document.getElementById('ftSafetyBookingId').value.trim();
    syncBookingInputs(bookingId);

    const payload = {
      booking_id: bookingId,
      appliance_category: document.getElementById('ftApplianceCatInput').value,
      line_voltage_v: Number(document.getElementById('ftLineVoltageInput').value),
      neutral_earth_voltage_v: Number(document.getElementById('ftNeutralEarthInput').value),
      leakage_current_ma: Number(document.getElementById('ftLeakageCurrentInput').value),
      earthing_status: document.getElementById('ftEarthingSelect').value,
      mcb_isolated: document.getElementById('ftChkMcbIsolated').checked,
      ppe_insulated_gloves: document.getElementById('ftChkGloves').checked,
      ppe_dielectric_boots: document.getElementById('ftChkBoots').checked,
      refrigerant_leak_check_ok: document.getElementById('ftChkRefrigerant').checked,
      technician_notes: document.getElementById('ftSafetyNotesInput').value.trim() || undefined,
    };

    try {
      const res = await window.FixConnectApi.post('/field-telemetry/safety-checklists', payload);
      const c = res?.data || {};
      if (c.passed) {
        showAlert(`Safety gate CLEARED (${c.safety_score_pct}%) - ${c.checklist_ref}`, 'success');
      } else {
        showAlert(
          `Safety gate FAILED (${c.safety_score_pct}%): ${(c.failure_reasons || []).join('; ')}`,
          'danger'
        );
      }
      await refreshSnapshot();
    } catch (err) {
      showAlert(err.message || 'Safety checklist submission failed', 'danger');
    }
  }

  function handleDeviceGps() {
    if (!navigator.geolocation) {
      showAlert('Browser Geolocation API is unavailable; enter Vijayawada coordinates manually.', 'warning');
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        document.getElementById('ftCurrLatInput').value = pos.coords.latitude.toFixed(6);
        document.getElementById('ftCurrLonInput').value = pos.coords.longitude.toFixed(6);
        if (pos.coords.accuracy) {
          document.getElementById('ftAccuracyInput').value = Math.max(1, Math.round(pos.coords.accuracy));
        }
        showAlert('Captured device GPS coordinates.', 'info');
      },
      (err) => {
        showAlert(`Geolocation error: ${err.message}`, 'warning');
      },
      { enableHighAccuracy: true, timeout: 8000 }
    );
  }

  document.addEventListener('DOMContentLoaded', async () => {
    if (!window.FixConnectApi) return;

    const auth = await window.FixConnectApi.auth.requireAuth('TECHNICIAN');
    if (!auth) return;
    state.auth = auth;

    const badge = document.getElementById('ftTechIdentityBadge');
    if (badge) {
      badge.textContent = auth.profile?.name || auth.user?.email || 'Technician';
    }

    document.getElementById('ftBookingSelect')?.addEventListener('change', (e) => {
      if (e.target.value) {
        syncBookingInputs(e.target.value);
        loadBookingTelemetry(e.target.value);
      }
    });
    document.getElementById('ftBookingIdInput')?.addEventListener('change', (e) => {
      syncBookingInputs(e.target.value);
    });
    document.getElementById('ftSafetyBookingId')?.addEventListener('change', (e) => {
      syncBookingInputs(e.target.value);
    });

    document.getElementById('ftCheckinForm')?.addEventListener('submit', handlePingSubmit);
    document.getElementById('ftSafetyForm')?.addEventListener('submit', handleSafetySubmit);
    document.getElementById('ftRecomputeEtaBtn')?.addEventListener('click', handleRecomputeEta);
    document.getElementById('ftUseDeviceGpsBtn')?.addEventListener('click', handleDeviceGps);
    document.getElementById('ftRefreshBtn')?.addEventListener('click', refreshSnapshot);
    document.getElementById('ftLoadLiveBookingBtn')?.addEventListener('click', () => {
      loadBookingTelemetry(document.getElementById('ftBookingIdInput').value);
    });

    await refreshSnapshot();
  });
})();
