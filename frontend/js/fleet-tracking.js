/**
 * FixConnect - Fleet Tracking, Workload Fatigue & Field Mobility Controller
 * Connects admin/fleet-management.html to /api/technicians/fleet/overview.
 */

(function () {
    'use strict';

    function resolveApiBaseUrl() {
        if (typeof window === 'undefined') return 'http://127.0.0.1:5000/api';
        const origin = window.location.origin;
        if (!origin || origin === 'null' || window.location.protocol === 'file:') {
            return 'http://127.0.0.1:5000/api';
        }
        if (origin.includes('localhost') || origin.includes('127.0.0.1')) {
            return `${origin}/api`;
        }
        return '/api';
    }

    function escapeHtml(value) {
        return String(value ?? '')
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    function authHeaders() {
        const token = (typeof sessionStorage !== 'undefined')
            ? sessionStorage.getItem('fixconnect_access_token')
            : null;
        return {
            'Accept': 'application/json',
            ...(token ? { 'Authorization': `Bearer ${token}` } : {})
        };
    }

    class FleetTrackingController {
        constructor() {
            this.apiBase = resolveApiBaseUrl();
            this.fleet = [];
            this.canvas = null;
            this.ctx = null;
            this.init();
        }

        async init() {
            this.initCanvas();
            await this.loadFleetOverview();
        }

        initCanvas() {
            this.canvas = document.getElementById('fleetRadarCanvas');
            if (this.canvas) {
                this.ctx = this.canvas.getContext('2d');
            }
        }

        async loadFleetOverview() {
            const tbody = document.getElementById('fleetTableBody');
            try {
                const resp = await fetch(`${this.apiBase}/technicians/fleet/overview`, {
                    headers: authHeaders(),
                    credentials: 'include'
                });
                const payload = await resp.json();
                if (!resp.ok || !payload.data) throw new Error(payload.message || `HTTP ${resp.status}`);

                const d = payload.data;
                this.fleet = d.fleet || [];
                const elKm = document.getElementById('fleetTotalKm');
                const elInr = document.getElementById('fleetTotalFuelInr');
                if (elKm) elKm.textContent = `${Number(d.total_distance_km || 0).toFixed(1)} km`;
                if (elInr) elInr.textContent = `₹${Number(d.total_fuel_allowance_inr || 0).toFixed(2)}`;

                this.renderFleetTable();
                this.drawRadarSnapshot();
            } catch (err) {
                if (tbody) {
                    tbody.innerHTML = `<tr><td colspan="7" class="text-center text-danger py-3">Failed to load live fleet overview: ${escapeHtml(err.message)}</td></tr>`;
                }
            }
        }

        drawRadarSnapshot() {
            if (!this.canvas || !this.ctx) return;
            const width = this.canvas.width;
            const height = this.canvas.height;

            this.ctx.fillStyle = '#0f172a';
            this.ctx.fillRect(0, 0, width, height);

            this.ctx.strokeStyle = '#0284c7';
            this.ctx.lineWidth = 14;
            this.ctx.beginPath();
            this.ctx.moveTo(0, height * 0.7);
            this.ctx.bezierCurveTo(width * 0.3, height * 0.8, width * 0.7, height * 0.6, width, height * 0.75);
            this.ctx.stroke();

            this.ctx.strokeStyle = '#1e293b';
            this.ctx.lineWidth = 1;
            for (let r = 50; r < width; r += 70) {
                this.ctx.beginPath();
                this.ctx.arc(width / 2, height / 2, r, 0, Math.PI * 2);
                this.ctx.stroke();
            }

            this.fleet.forEach(tech => {
                const x = Math.max(20, Math.min(width - 40, ((tech.lon - 80.58) / 0.14) * width));
                const y = Math.max(20, Math.min(height - 20, height - (((tech.lat - 16.48) / 0.08) * height)));
                this.ctx.fillStyle = tech.availability === 'AVAILABLE' ? '#10b981' : (tech.availability === 'BUSY' ? '#f59e0b' : '#64748b');
                this.ctx.beginPath();
                this.ctx.arc(x, y, 7, 0, Math.PI * 2);
                this.ctx.fill();

                this.ctx.fillStyle = '#f8fafc';
                this.ctx.font = '11px sans-serif';
                this.ctx.fillText(tech.name, x + 10, y + 4);
            });
        }

        renderFleetTable() {
            const tbody = document.getElementById('fleetTableBody');
            if (!tbody) return;
            if (!this.fleet.length) {
                tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted py-3">No active fleet units found.</td></tr>';
                return;
            }
            tbody.innerHTML = '';
            this.fleet.forEach(tech => {
                const tr = document.createElement('tr');
                tr.innerHTML = `
                    <td class="fw-bold">${escapeHtml(tech.name)}</td>
                    <td class="small text-muted">${escapeHtml(tech.vehicle)}</td>
                    <td><span class="badge bg-light text-dark">${escapeHtml(tech.ward)}</span></td>
                    <td class="fw-semibold">${escapeHtml(tech.fatigue_level)} (${Number(tech.fatigue_score || 0).toFixed(0)}/100)</td>
                    <td>${Number(tech.odometer_km_today || 0).toFixed(1)} km</td>
                    <td class="fw-bold text-success">₹${Number(tech.fuel_allowance_inr || 0).toFixed(2)}</td>
                    <td><span class="badge ${tech.availability === 'AVAILABLE' ? 'bg-success' : 'bg-warning text-dark'}">${escapeHtml(tech.availability)}</span></td>
                `;
                tbody.appendChild(tr);
            });
        }
    }

    if (typeof document !== 'undefined') {
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', () => {
                window.fixConnectFleet = new FleetTrackingController();
            });
        } else {
            window.fixConnectFleet = new FleetTrackingController();
        }
    }
})();
