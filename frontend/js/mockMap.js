/**
 * FIXCONNECT - Interactive Mock Map Engine (mockMap.js)
 * Standalone visual mapping engine - ZERO Google Maps API dependencies.
 * Renders stylized Vijayawada geography, roads, landmarks, customer pin & nearby technician markers.
 */

class FixConnectMockMap {
  constructor(containerId, options = {}) {
    this.container = document.getElementById(containerId);
    if (!this.container) return;

    this.options = Object.assign({
      centerLocation: { name: 'Benz Circle, Vijayawada', x: 50, y: 50 },
      technicians: window.FC_MOCK_DATA ? window.FC_MOCK_DATA.technicians : [],
      onMarkerClick: null,
      radiusKm: 10
    }, options);

    this.activeTechnician = null;
    this.init();
  }

  init() {
    this.container.innerHTML = `
      <div class="fc-map-wrapper">
        <!-- Map Canvas / SVG Background Layer -->
        <div class="fc-map-canvas-container" id="fcMapCanvas">
          <svg class="fc-map-vector-overlay" viewBox="0 0 1000 600" preserveAspectRatio="none">
            <defs>
              <linearGradient id="riverGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                <stop offset="0%" stop-color="#bae6fd" stop-opacity="0.8"/>
                <stop offset="100%" stop-color="#7dd3fc" stop-opacity="0.9"/>
              </linearGradient>
            </defs>

            <!-- Krishna River stylized path -->
            <path d="M 0,420 Q 250,470 450,440 T 800,520 T 1000,560 L 1000,600 L 0,600 Z" fill="url(#riverGrad)" />
            <text x="750" y="550" fill="#0284c7" font-size="14" font-weight="700" letter-spacing="3" opacity="0.6">KRISHNA RIVER</text>

            <!-- Major Roads / Arteries -->
            <line x1="100" y1="0" x2="900" y2="600" stroke="#cbd5e1" stroke-width="8" stroke-linecap="round" />
            <line x1="0" y1="300" x2="1000" y2="280" stroke="#cbd5e1" stroke-width="10" stroke-linecap="round" />
            <line x1="500" y1="0" x2="500" y2="600" stroke="#cbd5e1" stroke-width="8" stroke-linecap="round" />
            <circle cx="500" cy="290" r="45" fill="none" stroke="#94a3b8" stroke-width="4" stroke-dasharray="6,6" />

            <!-- Road Labels -->
            <text x="520" y="120" fill="#64748b" font-size="12" font-weight="600">Bandar Road (MG Road)</text>
            <text x="120" y="270" fill="#64748b" font-size="12" font-weight="600">Eluru Road</text>
            <text x="515" y="325" fill="#2563eb" font-size="13" font-weight="700">Benz Circle Junction</text>
          </svg>

          <!-- Radar Pulse Effect around Customer Location -->
          <div class="fc-radar-pulse" style="left: 50%; top: 48%;"></div>
          <div class="fc-radar-pulse fc-radar-pulse-2" style="left: 50%; top: 48%;"></div>

          <!-- Customer Pin -->
          <div class="fc-map-marker fc-marker-customer" style="left: 50%; top: 48%;" title="Your Location: Benz Circle, Vijayawada">
            <div class="fc-marker-customer-pin">
              <i class="bi bi-house-door-fill"></i>
            </div>
            <div class="fc-marker-customer-badge">
              <i class="bi bi-geo-alt-fill text-danger me-1"></i>You (Vijayawada)
            </div>
          </div>

          <!-- Dynamic Technician Markers Container -->
          <div id="fcMapTechMarkers"></div>
        </div>

        <!-- Top Left Map Controls Overlay -->
        <div class="fc-map-overlay-header">
          <div class="d-flex align-items-center gap-2">
            <span class="badge bg-primary px-2 py-1"><i class="bi bi-radar"></i> LIVE SCAN</span>
            <span class="fc-fw-bold text-dark" style="font-size:0.875rem;">Vijayawada Urban Service Area</span>
          </div>
          <span class="text-muted" style="font-size:0.8rem;">| 10 km Active Radar</span>
        </div>

        <!-- Top Right Map Navigation Controls -->
        <div class="fc-map-overlay-controls">
          <button type="button" class="fc-map-control-btn" title="Recenter on Customer Location" onclick="window.activeMap && window.activeMap.recenter()">
            <i class="bi bi-crosshair"></i>
          </button>
          <button type="button" class="fc-map-control-btn" title="Refresh Live Technicians" onclick="window.activeMap && window.activeMap.renderMarkers()">
            <i class="bi bi-arrow-repeat"></i>
          </button>
        </div>

        <!-- Bottom Slide-up Popup Card for selected Technician -->
        <div id="fcMapPopupCard" class="fc-map-popup-card" style="display: none;"></div>
      </div>
    `;

    this.renderMarkers();
    window.activeMap = this;
  }

  renderMarkers() {
    const markersContainer = document.getElementById('fcMapTechMarkers');
    if (!markersContainer) return;

    markersContainer.innerHTML = '';
    const techs = this.options.technicians || [];

    techs.forEach(tech => {
      const marker = document.createElement('div');
      marker.className = `fc-map-marker fc-marker-tech ${this.activeTechnician === tech.id ? 'active' : ''}`;
      marker.style.left = `${tech.mapCoords.x}%`;
      marker.style.top = `${tech.mapCoords.y}%`;
      marker.id = `marker-${tech.id}`;

      marker.innerHTML = `
        <div class="fc-marker-tech-bubble">
          <img src="${tech.avatar}" alt="${tech.name}" class="fc-marker-tech-img" />
          <div>
            <div class="fc-marker-tech-label">${tech.name}</div>
            <div class="d-flex align-items-center gap-1">
              <span class="fc-marker-tech-rating">★ ${tech.rating}</span>
              <span class="fc-marker-tech-dist">(${tech.distance} km)</span>
            </div>
          </div>
        </div>
        <div class="fc-marker-pointer"></div>
      `;

      marker.addEventListener('click', (e) => {
        e.stopPropagation();
        this.selectTechnician(tech);
      });

      markersContainer.appendChild(marker);
    });
  }

  selectTechnician(tech) {
    this.activeTechnician = tech.id;
    this.renderMarkers();

    const popup = document.getElementById('fcMapPopupCard');
    if (!popup) return;

    // Detect path prefix
    const isRoot = window.location.pathname.endsWith('index.html') || window.location.pathname.endsWith('/');
    const prefix = isRoot ? 'frontend/customer/' : '';

    popup.style.display = 'block';
    popup.innerHTML = `
      <div class="d-flex align-items-center justify-content-between mb-2">
        <span class="badge bg-success-subtle text-success fc-fw-bold" style="font-size:0.75rem;">
          <i class="bi bi-circle-fill me-1" style="font-size:0.5rem;"></i>${tech.availability}
        </span>
        <button type="button" class="btn-close btn-close-sm" style="font-size:0.7rem;" onclick="document.getElementById('fcMapPopupCard').style.display='none'"></button>
      </div>
      <div class="d-flex align-items-center gap-3 mb-3">
        <img src="${tech.avatar}" class="rounded-circle" style="width: 52px; height: 52px; object-fit: cover; border: 2px solid #2563eb;" />
        <div class="flex-grow-1">
          <h6 class="mb-0 fc-fw-bold">${tech.name} <i class="bi bi-patch-check-fill text-primary" title="Verified"></i></h6>
          <div class="text-muted small">${tech.specialty} • ${tech.experience} exp</div>
          <div class="d-flex align-items-center gap-2 mt-1 small">
            <span class="text-warning fc-fw-bold">★ ${tech.rating}</span>
            <span class="text-muted">(${tech.reviewsCount} reviews)</span>
            <span class="badge bg-primary-subtle text-primary">Reliability: ${tech.reliabilityScore}/100</span>
          </div>
        </div>
      </div>
      <div class="d-flex align-items-center justify-content-between p-2 bg-light rounded mb-3" style="font-size:0.85rem;">
        <div><i class="bi bi-pin-map text-danger me-1"></i>Distance: <strong>${tech.distance} km away</strong></div>
        <div>Inspection Fee: <strong class="text-primary">₹${tech.inspectionFee}</strong></div>
      </div>
      <div class="d-flex gap-2">
        <a href="${prefix}technician-profile.html?id=${tech.id}" class="fc-btn fc-btn-outline fc-btn-sm flex-grow-1">
          View Profile
        </a>
        <a href="${prefix}book-technician.html?techId=${tech.id}" class="fc-btn fc-btn-primary fc-btn-sm flex-grow-1">
          Book Technician (₹0 Fee)
        </a>
      </div>
    `;

    if (typeof this.options.onMarkerClick === 'function') {
      this.options.onMarkerClick(tech);
    }
  }

  recenter() {
    this.activeTechnician = null;
    const popup = document.getElementById('fcMapPopupCard');
    if (popup) popup.style.display = 'none';
    this.renderMarkers();
    if (window.FCUtils) {
      window.FCUtils.showToast('Recentered map on Vijayawada customer coordinates', 'info');
    }
  }
}

window.FixConnectMockMap = FixConnectMockMap;
