/**
 * FIXCONNECT - Analytics & Performance Dashboard Controller (frontend/js/analytics-dashboard.js)
 * Native HTML5 Canvas & SVG Chart Visualizer with ZERO external charting libraries.
 * 100% offline client-side rendering.
 */

class AnalyticsDashboardController {
    constructor() {
        this.data = {
            monthlyRevenue: [
                { month: 'Apr', gross: 42000, net: 6300 },
                { month: 'May', gross: 68000, net: 10200 }, // Summer peak (AC/fridge)
                { month: 'Jun', gross: 59000, net: 8850 },
                { month: 'Jul', gross: 51000, net: 7650 },
                { month: 'Aug', gross: 54000, net: 8100 },
                { month: 'Sep', gross: 63000, net: 9450 }
            ],
            categoryShares: [
                { label: 'Washing Machine', percent: 38, color: '#3b82f6' },
                { label: 'Refrigerator', percent: 28, color: '#10b981' },
                { label: 'Air Conditioner', percent: 20, color: '#f59e0b' },
                { label: 'Microwave', percent: 8, color: '#8b5cf6' },
                { label: 'Water Purifier', percent: 6, color: '#06b6d4' }
            ],
            wardHeatmap: [
                { ward: 'Benz Circle (Ward 22)', bookings: 142, slaOnTime: 96.4 },
                { ward: 'Governorpet (Ward 11)', bookings: 118, slaOnTime: 94.2 },
                { ward: 'Patamata (Ward 26)', bookings: 98, slaOnTime: 95.8 },
                { ward: 'One Town (Ward 7)', bookings: 86, slaOnTime: 91.5 },
                { ward: 'Auto Nagar (Ward 29)', bookings: 74, slaOnTime: 98.1 }
            ]
        };
        this.init();
    }

    init() {
        this.renderRevenueBarChart();
        this.renderCategoryDonut();
        this.renderWardTable();
    }

    renderRevenueBarChart() {
        const svg = document.getElementById('analyticsRevenueSvg');
        if (!svg) return;

        const w = 500;
        const h = 220;
        const padL = 45;
        const padB = 30;
        const padT = 20;
        const padR = 20;

        const maxVal = 75000;
        const barWidth = 32;
        const spacing = (w - padL - padR) / this.data.monthlyRevenue.length;

        let elements = `
            <!-- Gridlines -->
            <line x1="${padL}" y1="${padT}" x2="${w - padR}" y2="${padT}" stroke="#334155" stroke-dasharray="3,3" />
            <line x1="${padL}" y1="${padT + 80}" x2="${w - padR}" y2="${padT + 80}" stroke="#334155" stroke-dasharray="3,3" />
            <line x1="${padL}" y1="${h - padB}" x2="${w - padR}" y2="${h - padB}" stroke="#475569" stroke-width="1.5" />
            <text x="${padL - 6}" y="${padT + 4}" fill="#64748b" font-size="10" text-anchor="end">₹75k</text>
            <text x="${padL - 6}" y="${padT + 84}" fill="#64748b" font-size="10" text-anchor="end">₹40k</text>
            <text x="${padL - 6}" y="${h - padB}" fill="#64748b" font-size="10" text-anchor="end">₹0</text>
        `;

        this.data.monthlyRevenue.forEach((d, idx) => {
            const x = padL + idx * spacing + (spacing - barWidth) / 2;
            const barH = (d.gross / maxVal) * (h - padB - padT);
            const y = h - padB - barH;

            // Platform net commission bar overlay
            const netH = (d.net / maxVal) * (h - padB - padT);
            const netY = h - padB - netH;

            elements += `
                <g class="bar-group cursor-pointer">
                    <!-- Gross Bar -->
                    <rect x="${x}" y="${y}" width="${barWidth}" height="${barH}" rx="6" fill="#3b82f6" />
                    <!-- Platform Net 15% Share -->
                    <rect x="${x}" y="${netY}" width="${barWidth}" height="${netH}" rx="6" fill="#10b981" />
                    <text x="${x + barWidth / 2}" y="${h - padB + 16}" fill="#94a3b8" font-size="11" font-weight="bold" text-anchor="middle">${d.month}</text>
                    <title>${d.month}: Gross ₹${d.gross} | 15% Net ₹${d.net}</title>
                </g>
            `;
        });

        svg.innerHTML = elements;
    }

    renderCategoryDonut() {
        const svg = document.getElementById('analyticsCategorySvg');
        if (!svg) return;

        const cx = 110;
        const cy = 110;
        const r = 70;
        const strokeWidth = 24;
        const circumference = 2 * Math.PI * r;

        let accumulatedPercent = 0;
        let elements = '';

        this.data.categoryShares.forEach(cat => {
            const strokeDasharray = `${(cat.percent / 100) * circumference} ${circumference}`;
            const strokeDashoffset = -((accumulatedPercent / 100) * circumference);

            elements += `
                <circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="${cat.color}" stroke-width="${strokeWidth}"
                    stroke-dasharray="${strokeDasharray}" stroke-dashoffset="${strokeDashoffset}"
                    class="transition-all duration-500 hover:opacity-80">
                    <title>${cat.label}: ${cat.percent}%</title>
                </circle>
            `;
            accumulatedPercent += cat.percent;
        });

        // Center label
        elements += `
            <text x="${cx}" y="${cy - 4}" fill="#f8fafc" font-size="18" font-weight="bold" text-anchor="middle">100%</text>
            <text x="${cx}" y="${cy + 14}" fill="#64748b" font-size="10" font-weight="bold" text-anchor="middle">SHARE</text>
        `;

        svg.innerHTML = elements;

        // Render legend
        const legend = document.getElementById('analyticsCategoryLegend');
        if (legend) {
            legend.innerHTML = this.data.categoryShares.map(cat => `
                <div class="flex items-center justify-between text-xs py-1">
                    <div class="flex items-center gap-2">
                        <span class="w-3 h-3 rounded-full" style="background-color: ${cat.color};"></span>
                        <span class="text-slate-700 dark:text-slate-300 font-medium">${cat.label}</span>
                    </div>
                    <span class="font-bold text-slate-900 dark:text-white">${cat.percent}%</span>
                </div>
            `).join('');
        }
    }

    renderWardTable() {
        const tbody = document.getElementById('analyticsWardTbody');
        if (!tbody) return;

        tbody.innerHTML = this.data.wardHeatmap.map(w => `
            <tr class="border-b border-slate-100 dark:border-slate-800 text-xs">
                <td class="py-2.5 font-bold text-slate-800 dark:text-slate-200">${w.ward}</td>
                <td class="py-2.5 font-semibold text-slate-900 dark:text-white">${w.bookings} visits</td>
                <td class="py-2.5">
                    <span class="px-2 py-0.5 rounded-full font-bold ${w.slaOnTime >= 95 ? 'bg-emerald-100 text-emerald-700' : 'bg-amber-100 text-amber-700'}">
                        ${w.slaOnTime}%
                    </span>
                </td>
            </tr>
        `).join('');
    }
}

document.addEventListener('DOMContentLoaded', () => {
    window.fcAnalytics = new AnalyticsDashboardController();
});
