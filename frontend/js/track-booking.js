/**
 * FIXCONNECT - Real-Time Booking Tracking Controller (frontend/js/track-booking.js)
 * Manages live booking lifecycle milestones, technician GPS location simulation,
 * ETA countdown, and interactive status step updates.
 * STRICT ZERO EXTERNAL API DEPENDENCY.
 */

class BookingTracker {
  constructor() {
    this.bookingId = this.extractBookingId();
    this.bookingData = null;
    this.etaInterval = null;
    this.remainingMinutes = 24;
    this.init();
  }

  extractBookingId() {
    const params = new URLSearchParams(window.location.search);
    return params.get('id') || 'BK-8021';
  }

  async init() {
    await this.fetchBookingDetails();
    this.renderStepper();
    this.renderTechnicianCard();
    this.setupEventListeners();
    this.startEtaSimulation();
  }

  async fetchBookingDetails() {
    try {
      if (window.FixConnectApi && window.FixConnectApi.bookings) {
        const res = await window.FixConnectApi.bookings.get(this.bookingId);
        this.bookingData = res.data || res;
      }
    } catch (e) {
      console.warn('[Tracker] Using local booking state fallback:', e.message);
      this.bookingData = {
        id: this.bookingId,
        device_type: 'Samsung Front Load Washing Machine',
        category: 'Washing Machine',
        symptom: 'Loud thumping noise during spin cycle',
        status: 'ON_THE_WAY',
        booking_date: 'Today',
        time_slot: '02:30 PM - 04:30 PM',
        technician_name: 'Ravi Kumar',
        technician_phone: '+91 98490 55667',
        technician_rating: 4.9,
        technician_specialty: 'Washing Machine Specialist',
        customer_address: 'Flat 402, Sri Krishna Heights, Benz Circle, Vijayawada',
        inspection_fee: 199.0,
        booking_fee: 0.0
      };
    }
  }

  renderStepper() {
    const milestones = [
      { key: 'BOOKED', label: 'Booking Placed', desc: '₹0 booking fee verified' },
      { key: 'ASSIGNED', label: 'Technician Matched', desc: 'Verified local specialist' },
      { key: 'ON_THE_WAY', label: 'En Route', desc: 'Technician travelling to address' },
      { key: 'ARRIVED', label: 'Arrived at Doorstep', desc: 'Identity verification & OTP' },
      { key: 'INSPECTION', label: 'Diagnostic Check', desc: 'Fixed ₹199 inspection fee' },
      { key: 'REPAIR', label: 'Repair in Progress', desc: 'Estimate approved by customer' },
      { key: 'COMPLETED', label: 'Service Completed', desc: '30-Day warranty activated' }
    ];

    const currentStatus = this.bookingData ? this.bookingData.status : 'ON_THE_WAY';
    const activeIndex = this.getMilestoneIndex(currentStatus);

    const container = document.getElementById('trackingStepperContainer');
    if (!container) return;

    container.innerHTML = `
      <div class="fc-stepper-track position-relative my-4">
        <div class="progress position-absolute top-50 start-0 w-100 translate-middle-y" style="height: 4px; z-index: 1;">
          <div class="progress-bar bg-primary" role="progressbar" style="width: ${(activeIndex / (milestones.length - 1)) * 100}%;"></div>
        </div>
        <div class="d-flex justify-content-between position-relative" style="z-index: 2;">
          ${milestones.map((m, idx) => {
            const isCompleted = idx <= activeIndex;
            const isCurrent = idx === activeIndex;
            return `
              <div class="text-center" style="max-width: 90px;">
                <div class="rounded-circle d-flex align-items-center justify-content-center mx-auto shadow-sm ${
                  isCompleted ? 'bg-primary text-white' : 'bg-white text-muted border border-2'
                }" style="width: 36px; height: 36px; font-weight: bold; ${isCurrent ? 'box-shadow: 0 0 0 4px rgba(37,99,235,0.25)!important;' : ''}">
                  ${isCompleted ? '<i class="bi bi-check2"></i>' : idx + 1}
                </div>
                <div class="small fw-bold mt-2 ${isCurrent ? 'text-primary' : (isCompleted ? 'text-dark' : 'text-muted')}">${m.label}</div>
                <div class="text-secondary d-none d-md-block" style="font-size: 0.68rem;">${m.desc}</div>
              </div>
            `;
          }).join('')}
        </div>
      </div>
    `;
  }

  getMilestoneIndex(status) {
    const map = {
      'BOOKED': 0,
      'ASSIGNED': 1,
      'ACCEPTED': 1,
      'ON_THE_WAY': 2,
      'ARRIVED': 3,
      'INSPECTION_STARTED': 4,
      'INSPECTION_COMPLETED': 4,
      'ESTIMATE_PROVIDED': 4,
      'REPAIR_APPROVED': 5,
      'REPAIR_IN_PROGRESS': 5,
      'COMPLETED': 6
    };
    return map[status] ?? 2;
  }

  renderTechnicianCard() {
    const techNameEl = document.getElementById('trackTechName');
    if (techNameEl && this.bookingData) techNameEl.textContent = this.bookingData.technician_name || 'Assigned Specialist';

    const techRatingEl = document.getElementById('trackTechRating');
    if (techRatingEl && this.bookingData) techRatingEl.textContent = `★ ${this.bookingData.technician_rating || 4.9}`;

    const bookingIdEl = document.getElementById('trackBookingId');
    if (bookingIdEl) bookingIdEl.textContent = this.bookingId;

    const deviceEl = document.getElementById('trackDeviceName');
    if (deviceEl && this.bookingData) deviceEl.textContent = this.bookingData.device_type || 'Appliance';
  }

  startEtaSimulation() {
    const etaEl = document.getElementById('trackLiveEta');
    if (!etaEl) return;

    this.etaInterval = setInterval(() => {
      if (this.remainingMinutes > 3) {
        this.remainingMinutes -= 1;
        etaEl.textContent = `${this.remainingMinutes} Mins`;
      }
    }, 15000);
  }

  setupEventListeners() {
    const callBtn = document.getElementById('btnCallTech');
    if (callBtn) {
      callBtn.addEventListener('click', () => {
        if (window.FCUtils) {
          window.FCUtils.showToast('Connecting via masked secure proxy (+91 866-244-FIX)...', 'info');
        }
      });
    }

    const sosBtn = document.getElementById('btnReportNoShow');
    if (sosBtn) {
      sosBtn.addEventListener('click', () => {
        if (window.location) {
          window.location.href = `failure-handling.html?id=${this.bookingId}`;
        }
      });
    }
  }
}

document.addEventListener('DOMContentLoaded', () => {
  window.fcTracker = new BookingTracker();
});
