/**
 * FIXCONNECT - Pure SVG Mock Charts Engine (mockCharts.js)
 * High performance, zero external libraries, zero API keys.
 * Renders Bar, Donut, Area, and Sparkline charts with interactive tooltips.
 */

const FCMockCharts = {
  // 1. Area / Line Trend Chart (Revenue & Bookings over months)
  renderAreaChart(containerId, series = [], categories = []) {
    const container = document.getElementById(containerId);
    if (!container) return;

    const width = 600;
    const height = 240;
    const padding = { top: 20, right: 30, bottom: 40, left: 50 };
    const chartW = width - padding.left - padding.right;
    const chartH = height - padding.top - padding.bottom;

    const maxVal = Math.max(...series) * 1.15 || 100;
    const points = series.map((val, idx) => {
      const x = padding.left + (idx / (series.length - 1)) * chartW;
      const y = padding.top + chartH - (val / maxVal) * chartH;
      return { x, y, val, cat: categories[idx] || '' };
    });

    const pathD = points.reduce((acc, pt, idx) => {
      return idx === 0 ? `M ${pt.x},${pt.y}` : `${acc} L ${pt.x},${pt.y}`;
    }, '');

    const areaD = `${pathD} L ${points[points.length - 1].x},${padding.top + chartH} L ${points[0].x},${padding.top + chartH} Z`;

    const svg = `
      <svg viewBox="0 0 ${width} ${height}" class="w-100" style="overflow:visible;">
        <defs>
          <linearGradient id="areaFillGrad" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="#2563eb" stop-opacity="0.35"/>
            <stop offset="100%" stop-color="#2563eb" stop-opacity="0.0"/>
          </linearGradient>
        </defs>

        <!-- Horizontal gridlines -->
        ${[0, 0.25, 0.5, 0.75, 1].map(ratio => {
          const y = padding.top + chartH * (1 - ratio);
          const v = Math.round(maxVal * ratio);
          return `
            <line x1="${padding.left}" y1="${y}" x2="${width - padding.right}" y2="${y}" stroke="#e2e8f0" stroke-dasharray="4,4" />
            <text x="${padding.left - 10}" y="${y + 4}" font-size="10" fill="#94a3b8" text-anchor="end">${v >= 1000 ? (v/1000).toFixed(0)+'k' : v}</text>
          `;
        }).join('')}

        <!-- Gradient Area Fill -->
        <path d="${areaD}" fill="url(#areaFillGrad)" />

        <!-- Line Stroke -->
        <path d="${pathD}" fill="none" stroke="#2563eb" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" />

        <!-- Interactive Points -->
        ${points.map((pt, i) => `
          <g class="chart-point" style="cursor:pointer;">
            <circle cx="${pt.x}" cy="${pt.y}" r="5" fill="#ffffff" stroke="#2563eb" stroke-width="2.5" />
            <title>${pt.cat}: ${pt.val.toLocaleString()}</title>
            <text x="${pt.x}" y="${height - 15}" font-size="11" fill="#64748b" text-anchor="middle" font-weight="600">${pt.cat}</text>
          </g>
        `).join('')}
      </svg>
    `;

    container.innerHTML = svg;
  },

  // 2. Bar Chart (Technician Performance / Problem Categories)
  renderBarChart(containerId, items = []) {
    const container = document.getElementById(containerId);
    if (!container) return;

    const width = 500;
    const height = 240;
    const padding = { top: 20, right: 20, bottom: 40, left: 40 };
    const chartW = width - padding.left - padding.right;
    const chartH = height - padding.top - padding.bottom;

    const maxVal = Math.max(...items.map(d => d.value)) * 1.15 || 100;
    const barWidth = Math.min(42, (chartW / items.length) * 0.65);
    const step = chartW / items.length;

    const svg = `
      <svg viewBox="0 0 ${width} ${height}" class="w-100" style="overflow:visible;">
        <!-- Gridlines -->
        ${[0, 0.5, 1].map(ratio => {
          const y = padding.top + chartH * (1 - ratio);
          return `<line x1="${padding.left}" y1="${y}" x2="${width - padding.right}" y2="${y}" stroke="#e2e8f0" stroke-dasharray="3,3" />`;
        }).join('')}

        <!-- Bars -->
        ${items.map((item, idx) => {
          const barH = (item.value / maxVal) * chartH;
          const x = padding.left + idx * step + (step - barWidth) / 2;
          const y = padding.top + chartH - barH;
          const color = item.color || '#0d9488';

          return `
            <g class="chart-bar" style="cursor:pointer;">
              <rect x="${x}" y="${y}" width="${barWidth}" height="${barH}" rx="4" fill="${color}">
                <title>${item.label}: ${item.value}</title>
              </rect>
              <text x="${x + barWidth / 2}" y="${y - 6}" font-size="10" font-weight="700" fill="#0f172a" text-anchor="middle">${item.value}</text>
              <text x="${x + barWidth / 2}" y="${height - 15}" font-size="11" fill="#64748b" text-anchor="middle" font-weight="500">${item.label}</text>
            </g>
          `;
        }).join('')}
      </svg>
    `;

    container.innerHTML = svg;
  },

  // 3. Donut Chart (Service Category Distribution)
  renderDonutChart(containerId, slices = []) {
    const container = document.getElementById(containerId);
    if (!container) return;

    const total = slices.reduce((sum, s) => sum + s.value, 0) || 1;
    const size = 200;
    const cx = size / 2;
    const cy = size / 2;
    const radius = 75;
    const strokeWidth = 26;

    let accumulatedAngle = 0;
    const circumference = 2 * Math.PI * radius;

    const paths = slices.map(s => {
      const ratio = s.value / total;
      const strokeDasharray = `${ratio * circumference} ${circumference}`;
      const strokeDashoffset = -accumulatedAngle * circumference;
      accumulatedAngle += ratio;

      return `
        <circle cx="${cx}" cy="${cy}" r="${radius}" fill="transparent"
          stroke="${s.color}" stroke-width="${strokeWidth}"
          stroke-dasharray="${strokeDasharray}"
          stroke-dashoffset="${strokeDashoffset}"
          style="transition: stroke-width 0.2s ease; cursor: pointer;">
          <title>${s.label}: ${s.value} (${Math.round(ratio * 100)}%)</title>
        </circle>
      `;
    }).join('');

    const legendHtml = `
      <div class="d-flex flex-wrap gap-2 justify-content-center mt-3" style="font-size:0.8rem;">
        ${slices.map(s => `
          <div class="d-flex align-items-center gap-1">
            <span style="width:10px; height:10px; border-radius:2px; background:${s.color};"></span>
            <span class="text-secondary">${s.label}: <strong>${Math.round((s.value/total)*100)}%</strong></span>
          </div>
        `).join('')}
      </div>
    `;

    container.innerHTML = `
      <div class="text-center">
        <svg viewBox="0 0 ${size} ${size}" width="160" height="160" style="transform: rotate(-90deg);">
          ${paths}
        </svg>
        ${legendHtml}
      </div>
    `;
  }
};

window.FCMockCharts = FCMockCharts;
