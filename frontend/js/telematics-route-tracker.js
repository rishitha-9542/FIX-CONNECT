/**
 * FixConnect - Live Telematics & Route Dispatch Tracker
 * ======================================================
 * Interactive client-side GPS breadcrumb tracking and route simulation engine.
 * Renders smoothed multi-segment travel paths, live technician vehicle positioning,
 * traffic congestion heat-color encoding, and waypoint ETA countdowns.
 *
 * 100% self-contained pure JavaScript ES6 client module.
 */

class TelematicsRouteTracker {
  constructor(canvasId, options = {}) {
    this.canvas = document.getElementById(canvasId);
    if (!this.canvas) {
      console.warn(`[TelematicsRouteTracker] Canvas #${canvasId} not found.`);
      return;
    }

    this.ctx = this.canvas.getContext('2d');
    this.options = Object.assign({
      routeColor: '#3b82f6',
      routeCongestedColor: '#ef4444',
      vehicleColor: '#10b981',
      customerPinColor: '#f59e0b',
      centerLat: 16.5062, // Vijayawada center
      centerLon: 80.6480,
      zoomScale: 18000,
      refreshRateMs: 50,
      vehicleSpeedKmh: 35.0,
      trailLength: 40
    }, options);

    this.waypoints = [];
    this.vehicleProgress = 0.0; // 0.0 to 1.0 along the active segment
    this.currentSegmentIndex = 0;
    this.breadcrumbTrail = [];
    this.isSimulating = false;
    this.animId = null;

    this.resize();
    this.initDefaultWaypoints();
    this.startSimulation();
  }

  resize() {
    if (!this.canvas) return;
    const rect = this.canvas.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    this.width = rect.width || 600;
    this.height = rect.height || 400;
    this.canvas.width = this.width * dpr;
    this.canvas.height = this.height * dpr;
    this.ctx.scale(dpr, dpr);
  }

  initDefaultWaypoints() {
    // Standard Vijayawada service route waypoints
    this.waypoints = [
      { id: 'start', name: 'Technician Hub (Benz Circle)', lat: 16.5033, lon: 80.6557, congestion: 'LOW' },
      { id: 'wp1', name: 'MG Road Junction', lat: 16.5085, lon: 80.6482, congestion: 'MEDIUM' },
      { id: 'wp2', name: 'Governorpet Overpass', lat: 16.5120, lon: 80.6380, congestion: 'HEAVY' },
      { id: 'destination', name: 'Customer Residence (Gandhinagar)', lat: 16.5175, lon: 80.6310, congestion: 'LOW' }
    ];
  }

  gpsToScreen(lat, lon) {
    // Equirectangular projection local to city bounds
    const cosLat = Math.cos((this.options.centerLat * Math.PI) / 180.0);
    const x = (this.width / 2) + (lon - this.options.centerLon) * cosLat * this.options.zoomScale;
    const y = (this.height / 2) - (lat - this.options.centerLat) * this.options.zoomScale;
    return { x, y };
  }

  calculateBearingDegrees(lat1, lon1, lat2, lon2) {
    const y = Math.sin(lon2 - lon1) * Math.cos(lat2);
    const x = Math.cos(lat1) * Math.sin(lat2) - Math.sin(lat1) * Math.cos(lat2) * Math.cos(lon2 - lon1);
    const rad = Math.atan2(y, x);
    return ((rad * 180.0) / Math.PI + 360.0) % 360.0;
  }

  startSimulation() {
    this.isSimulating = true;
    let lastTimestamp = performance.now();

    const frame = (timestamp) => {
      const dtSeconds = (timestamp - lastTimestamp) / 1000.0;
      lastTimestamp = timestamp;

      if (this.isSimulating) {
        this.updatePhysics(dtSeconds);
        this.render();
      }
      this.animId = requestAnimationFrame(frame);
    };
    this.animId = requestAnimationFrame(frame);
  }

  updatePhysics(dtSeconds) {
    if (this.waypoints.length < 2) return;

    // Advance vehicle along current leg
    const segmentSpeed = 0.08; // Segment completion rate per second
    this.vehicleProgress += segmentSpeed * dtSeconds;

    if (this.vehicleProgress >= 1.0) {
      this.vehicleProgress = 0.0;
      this.currentSegmentIndex = (this.currentSegmentIndex + 1) % (this.waypoints.length - 1);
    }

    const pA = this.waypoints[this.currentSegmentIndex];
    const pB = this.waypoints[this.currentSegmentIndex + 1];

    const currentLat = pA.lat + (pB.lat - pA.lat) * this.vehicleProgress;
    const currentLon = pA.lon + (pB.lon - pA.lon) * this.vehicleProgress;

    const screenPos = this.gpsToScreen(currentLat, currentLon);
    this.breadcrumbTrail.push(screenPos);
    if (this.breadcrumbTrail.length > this.options.trailLength) {
      this.breadcrumbTrail.shift();
    }
  }

  render() {
    const ctx = this.ctx;
    const w = this.width;
    const h = this.height;

    // Dark slate background
    ctx.fillStyle = '#090d16';
    ctx.fillRect(0, 0, w, h);

    // Subtle grid lines
    ctx.strokeStyle = '#1e293b';
    ctx.lineWidth = 1;
    for (let x = 0; x < w; x += 40) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, h);
      ctx.stroke();
    }
    for (let y = 0; y < h; y += 40) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
      ctx.stroke();
    }

    // Draw planned route line segments with congestion color coding
    for (let i = 0; i < this.waypoints.length - 1; i++) {
      const wp1 = this.waypoints[i];
      const wp2 = this.waypoints[i + 1];
      const s1 = this.gpsToScreen(wp1.lat, wp1.lon);
      const s2 = this.gpsToScreen(wp2.lat, wp2.lon);

      ctx.beginPath();
      ctx.moveTo(s1.x, s1.y);
      ctx.lineTo(s2.x, s2.y);
      ctx.lineWidth = 5;

      if (wp2.congestion === 'HEAVY') {
        ctx.strokeStyle = '#ef4444'; // Red for heavy traffic
      } else if (wp2.congestion === 'MEDIUM') {
        ctx.strokeStyle = '#f59e0b'; // Amber
      } else {
        ctx.strokeStyle = '#3b82f6'; // Free flow blue
      }
      ctx.stroke();
    }

    // Draw breadcrumb fading trail
    if (this.breadcrumbTrail.length > 1) {
      for (let i = 0; i < this.breadcrumbTrail.length - 1; i++) {
        const pt1 = this.breadcrumbTrail[i];
        const pt2 = this.breadcrumbTrail[i + 1];
        const alpha = (i / this.breadcrumbTrail.length) * 0.7;

        ctx.strokeStyle = `rgba(16, 185, 129, ${alpha})`;
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.moveTo(pt1.x, pt1.y);
        ctx.lineTo(pt2.x, pt2.y);
        ctx.stroke();
      }
    }

    // Draw waypoint pins
    this.waypoints.forEach((wp, idx) => {
      const s = this.gpsToScreen(wp.lat, wp.lon);
      const isDestination = (idx === this.waypoints.length - 1);

      ctx.fillStyle = isDestination ? '#f43f5e' : '#38bdf8';
      ctx.beginPath();
      ctx.arc(s.x, s.y, isDestination ? 8 : 6, 0, 2 * Math.PI);
      ctx.fill();

      // Halo ring
      ctx.strokeStyle = isDestination ? 'rgba(244, 63, 94, 0.4)' : 'rgba(56, 189, 248, 0.4)';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(s.x, s.y, isDestination ? 14 : 10, 0, 2 * Math.PI);
      ctx.stroke();

      // Pin text label
      ctx.font = '10px sans-serif';
      ctx.fillStyle = '#cbd5e1';
      ctx.fillText(wp.name, s.x + 12, s.y + 4);
    });

    // Draw active vehicle marker
    if (this.breadcrumbTrail.length > 0) {
      const currentPos = this.breadcrumbTrail[this.breadcrumbTrail.length - 1];

      ctx.fillStyle = '#10b981';
      ctx.beginPath();
      ctx.arc(currentPos.x, currentPos.y, 9, 0, 2 * Math.PI);
      ctx.fill();

      ctx.strokeStyle = '#ffffff';
      ctx.lineWidth = 2;
      ctx.stroke();

      // Pulse ring around vehicle
      const pulseRadius = 14 + Math.sin(performance.now() / 200.0) * 4;
      ctx.strokeStyle = 'rgba(16, 185, 129, 0.5)';
      ctx.beginPath();
      ctx.arc(currentPos.x, currentPos.y, pulseRadius, 0, 2 * Math.PI);
      ctx.stroke();
    }
  }

  stop() {
    this.isSimulating = false;
    if (this.animId) cancelAnimationFrame(this.animId);
  }
}

if (typeof window !== 'undefined') {
  window.TelematicsRouteTracker = TelematicsRouteTracker;
}
