/**
 * FixConnect - Fleet Tracking & Field Mobility Telematics Controller
 * Monitors real-time technician movements, two-wheeler fuel allowance (Rs 3.50/km),
 * railway crossing bottlenecks (Gunadala / Madhuranagar), and Vijayawada ward coverage.
 */

(function () {
    'use strict';

    const TECHNICIAN_FLEET = [
        { id: 101, name: "K. Venkat Rao", vehicle: "Honda Activa 6G (AP 16 CK 4912)", ward: "WARD_18_BENZ_CIRCLE", speed: 38, fuelKm: 24.5, lat: 16.4988, lon: 80.6592, status: "EN_ROUTE" },
        { id: 102, name: "Sk. Abdul Rahman", vehicle: "Bajaj Pulsar 150 (AP 16 BV 8810)", ward: "WARD_07_GOVERNORPET", speed: 0, fuelKm: 18.2, lat: 16.5124, lon: 80.6298, status: "AT_JOB_SITE" },
        { id: 103, name: "B. Srinivasulu", vehicle: "TVS Jupiter (AP 16 DU 2291)", ward: "WARD_28_AUTO_NAGAR", speed: 42, fuelKm: 31.0, lat: 16.4965, lon: 80.6812, status: "PARTS_PICKUP" },
        { id: 104, name: "M. Ramesh Babu", vehicle: "Hero Splendor (AP 16 EA 7712)", ward: "WARD_32_BHAVANIPURAM", speed: 32, fuelKm: 15.8, lat: 16.5298, lon: 80.5985, status: "EN_ROUTE" }
    ];

    class FleetTrackingController {
        constructor() {
            this.fleet = [...TECHNICIAN_FLEET];
            this.canvas = null;
            this.ctx = null;
            this.animId = null;
            this.init();
        }

        init() {
            this.initCanvas();
            this.renderFleetTable();
            this.updateAggregates();
            this.startMapSimulation();
        }

        initCanvas() {
            this.canvas = document.getElementById('fleetRadarCanvas');
            if (this.canvas) {
                this.ctx = this.canvas.getContext('2d');
            }
        }

        startMapSimulation() {
            if (!this.canvas || !this.ctx) return;
            const width = this.canvas.width;
            const height = this.canvas.height;

            const render = () => {
                // Background dark radar map
                this.ctx.fillStyle = '#0f172a';
                this.ctx.fillRect(0, 0, width, height);

                // Simulated Krishna river curve (Blue path)
                this.ctx.strokeStyle = '#0284c7';
                this.ctx.lineWidth = 14;
                this.ctx.beginPath();
                this.ctx.moveTo(0, height * 0.7);
                this.ctx.bezierCurveTo(width * 0.3, height * 0.8, width * 0.7, height * 0.6, width, height * 0.75);
                this.ctx.stroke();

                // Draw radar grid rings
                this.ctx.strokeStyle = '#1e293b';
                this.ctx.lineWidth = 1;
                for (let r = 50; r < width; r += 70) {
                    this.ctx.beginPath();
                    this.ctx.arc(width / 2, height / 2, r, 0, Math.PI * 2);
                    this.ctx.stroke();
                }

                // Render technician markers
                this.fleet.forEach((tech, i) => {
                    const x = (tech.lon - 80.58) / 0.14 * width;
                    const y = height - ((tech.lat - 16.48) / 0.08 * height);

                    // Marker pulse
                    this.ctx.fillStyle = tech.status === 'EN_ROUTE' ? '#10b981' : (tech.status === 'AT_JOB_SITE' ? '#3b82f6' : '#f59e0b');
                    this.ctx.beginPath();
                    this.ctx.arc(x, y, 7, 0, Math.PI * 2);
                    this.ctx.fill();

                    // Technician label
                    this.ctx.fillStyle = '#f8fafc';
                    this.ctx.font = '11px sans-serif';
                    this.ctx.fillText(tech.name.split(' ')[1] || tech.name, x + 10, y + 4);
                });

                this.animId = requestAnimationFrame(render);
            };

            this.animId = requestAnimationFrame(render);
        }

        renderFleetTable() {
            const tbody = document.getElementById('fleetTableBody');
            if (!tbody) return;

            tbody.innerHTML = '';
            this.fleet.forEach(tech => {
                const fuelAllowance = (tech.fuelKm * 3.50).toFixed(2);
                const tr = document.createElement('tr');
                tr.innerHTML = `
                    <td class="fw-bold">${tech.name}</td>
                    <td class="small text-muted">${tech.vehicle}</td>
                    <td><span class="badge bg-light text-dark">${tech.ward.replace('WARD_', 'W')}</span></td>
                    <td class="fw-bold ${tech.speed > 50 ? 'text-danger' : 'text-primary'}">${tech.speed} km/h</td>
                    <td>${tech.fuelKm.toFixed(1)} km</td>
                    <td class="fw-bold text-success">₹${fuelAllowance}</td>
                    <td><span class="badge ${tech.status === 'EN_ROUTE' ? 'bg-success' : 'bg-primary'}">${tech.status}</span></td>
                `;
                tbody.appendChild(tr);
            });
        }

        updateAggregates() {
            const totalKm = this.fleet.reduce((acc, curr) => acc + curr.fuelKm, 0);
            const totalFuelInr = (totalKm * 3.50).toFixed(2);

            const elKm = document.getElementById('fleetTotalKm');
            const elInr = document.getElementById('fleetTotalFuelInr');
            if (elKm) elKm.textContent = `${totalKm.toFixed(1)} km`;
            if (elInr) elInr.textContent = `₹${totalFuelInr}`;
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => {
            window.fixConnectFleet = new FleetTrackingController();
        });
    } else {
        window.fixConnectFleet = new FleetTrackingController();
    }
})();
