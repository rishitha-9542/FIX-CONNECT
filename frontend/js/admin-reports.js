/**
 * Admin Operational Reports & Analytics Controller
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

  async function loadReports() {
    try {
      const [kpisRes, heatmapRes, latencyRes, cohortsRes, forecastRes] = await Promise.all([
        FCAPI.get('/analytics/platform-kpis'),
        FCAPI.get('/analytics/neighborhood-heatmap'),
        FCAPI.get('/analytics/turnaround-latency'),
        FCAPI.get('/analytics/technician-cohorts'),
        FCAPI.get('/analytics/seasonal-forecast'),
      ]);

      const kpis = kpisRes?.data || {};
      const heatmap = heatmapRes?.data || [];
      const latency = latencyRes?.data || {};
      const cohorts = cohortsRes?.data || {};
      const forecast = forecastRes?.data || {};

      document.getElementById('repTotalBookings').textContent = kpis.total_bookings ?? kpis.total_completed_repairs ?? 0;
      document.getElementById('repCompletedRepairs').textContent = kpis.total_completed_repairs ?? 0;
      document.getElementById('repTotalGmv').textContent = `INR ${Number(kpis.gross_platform_gmv_inr || 0).toLocaleString('en-IN')}`;
      document.getElementById('repWarrantyRate').textContent = `${kpis.repeat_service_warranty_rate ?? 0}%`;
      document.getElementById('repOnTimeRate').textContent = `${latency.sla_on_time_arrival_rate ?? 100}%`;
      document.getElementById('repFirstVisitRate').textContent = `${latency.first_visit_resolution_rate ?? 0}%`;
      document.getElementById('repTotalTechs').textContent = cohorts.total_active_technicians ?? 0;

      const heatmapTbody = document.getElementById('heatmapReportTbody');
      if (heatmapTbody) {
        heatmapTbody.innerHTML = heatmap.map((h) => `
          <tr>
            <td class="fw-semibold">${esc(h.locality)}</td>
            <td class="font-monospace">${esc(h.pincode)}</td>
            <td>${esc(h.booking_count)}</td>
            <td>INR ${Number(h.avg_ticket_inr || 0).toFixed(2)}</td>
            <td><span class="badge bg-primary-subtle text-primary">${esc(h.density_index)}</span></td>
          </tr>
        `).join('') || '<tr><td colspan="5" class="text-center text-muted">No heatmap data available.</td></tr>';
      }

      const forecastTbody = document.getElementById('seasonalForecastTbody');
      if (forecastTbody) {
        const rows = forecast.forecast_by_category || [];
        forecastTbody.innerHTML = rows.map((f) => `
          <tr>
            <td class="fw-semibold">${esc(f.category)}</td>
            <td>+${esc(f.expected_growth_percent)}%</td>
            <td>${esc(f.primary_driver)}</td>
            <td>${esc(f.recommended_tech_reserve)} techs</td>
          </tr>
        `).join('');
      }
    } catch (err) {
      FCUtils.showToast(err.message || 'Unable to load analytics report', 'danger');
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    document.getElementById('exportCsvBtn')?.addEventListener('click', () => {
      window.location.href = '/api/analytics/reports/export?format=csv';
    });
    document.getElementById('refreshReportsBtn')?.addEventListener('click', loadReports);
    loadReports();
  });
})();
