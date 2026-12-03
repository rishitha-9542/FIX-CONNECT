/**
 * FIXCONNECT - Real-Time Booking Tracking, Reschedule & Slot Availability Controller
 * Connects track-booking.html to /api/bookings/... and /api/scheduler/... endpoints.
 * STRICT ZERO EXTERNAL API DEPENDENCY.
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
      'Content-Type': 'application/json',
      'Accept': 'application/json',
      ...(token ? { 'Authorization': `Bearer ${token}` } : {})
    };
  }

  class BookingTracker {
    constructor() {
      this.apiBase = resolveApiBaseUrl();
      this.bookingId = this.extractBookingId();
      this.bookingData = null;
      this.init();
    }

    extractBookingId() {
      if (typeof window === 'undefined') return 'BK-1001';
      const params = new URLSearchParams(window.location.search);
      return params.get('id') || 'BK-1001';
    }

    async init() {
      this.setupEventListeners();
      await Promise.all([this.fetchBookingDetails(), this.fetchTimeline()]);
    }

    showAlert(message, type = 'info') {
      const box = document.getElementById('scheduleActionAlert');
      if (!box) return;
      box.style.display = 'block';
      box.className = `alert alert-${type} mb-3`;
      box.textContent = message;
    }

    async fetchBookingDetails() {
      try {
        const resp = await fetch(`${this.apiBase}/bookings/${encodeURIComponent(this.bookingId)}`, {
          headers: authHeaders(),
          credentials: 'include'
        });
        const payload = await resp.json().catch(() => ({}));
        if (!resp.ok || !payload.data) {
          throw new Error(payload.message || `HTTP ${resp.status}`);
        }
        this.bookingData = payload.data;
        this.renderBookingSummary();
        this.updateTimelineStepper(this.bookingData.status);
      } catch (err) {
        this.showAlert(`Unable to load booking #${this.bookingId}: ${err.message}`, 'warning');
      }
    }

    async fetchTimeline() {
      const listEl = document.getElementById('bookingAuditTimelineList');
      if (!listEl) return;
      try {
        const resp = await fetch(`${this.apiBase}/bookings/${encodeURIComponent(this.bookingId)}/timeline`, {
          headers: authHeaders(),
          credentials: 'include'
        });
        const payload = await resp.json().catch(() => ({}));
        if (!resp.ok || !payload.data) throw new Error(payload.message || `HTTP ${resp.status}`);

        const events = payload.data.events || [];
        if (!events.length) {
          listEl.innerHTML = '<li class="list-group-item text-muted">No status events logged yet.</li>';
          return;
        }
        listEl.innerHTML = events.map(ev => `
          <li class="list-group-item d-flex justify-content-between align-items-start gap-2">
            <div>
              <strong>${escapeHtml(ev.to_status)}</strong>
              <div class="text-muted">${escapeHtml(ev.notes || '')}</div>
            </div>
            <span class="text-muted font-monospace">${escapeHtml((ev.created_at || '').slice(0, 16).replace('T', ' '))}</span>
          </li>
        `).join('');
      } catch (err) {
        listEl.innerHTML = `<li class="list-group-item text-danger">Timeline unavailable: ${escapeHtml(err.message)}</li>`;
      }
    }

    renderBookingSummary() {
      const b = this.bookingData;
      if (!b) return;
      const elId = document.getElementById('tbBookingId');
      const elBadge = document.getElementById('tbStatusBadge');
      const elTitle = document.getElementById('tbStatusTitle');
      const elSummary = document.getElementById('tbDeviceSummary');
      const elTechName = document.getElementById('techN');
      const elTechPhone = document.getElementById('techPh');
      const elDateInput = document.getElementById('txtRescheduleDate');

      if (elId) elId.textContent = b.id;
      if (elBadge) elBadge.textContent = String(b.status || '').replace(/_/g, ' ');
      if (elTitle) elTitle.textContent = `Booking ${b.id} — ${String(b.status || '').replace(/_/g, ' ')}`;
      if (elSummary) {
        elSummary.textContent = `${b.device_category || 'Appliance'} • ${b.problem_description || ''} • Scheduled: ${b.booking_date || ''} (${b.time_slot || ''})`;
      }
      if (elTechName) elTechName.textContent = b.technician_name || 'Assigned Specialist';
      if (elTechPhone) elTechPhone.textContent = b.technician_phone || 'Verified Partner';
      if (elDateInput && b.booking_date && !elDateInput.value) elDateInput.value = b.booking_date;
    }

    updateTimelineStepper(status) {
      const stageMap = {
        BOOKED: 0,
        ACCEPTED: 1,
        ON_THE_WAY: 2,
        ARRIVED: 3,
        INSPECTION_STARTED: 4,
        INSPECTION_COMPLETED: 4,
        ESTIMATE_GIVEN: 5,
        WAITING_FOR_APPROVAL: 6,
        REPAIR_APPROVED: 7,
        REPAIR_IN_PROGRESS: 8,
        COMPLETED: 9
      };
      const stages = ['booked', 'accepted', 'ontheway', 'arrived', 'inspection', 'estimate_given', 'approval', 'repair_approved', 'in_progress', 'completed'];
      const targetIdx = stageMap[status] ?? 0;

      stages.forEach((st, idx) => {
        const el = document.getElementById(`step-${st}`);
        if (!el) return;
        el.classList.remove('completed', 'active');
        if (idx < targetIdx) el.classList.add('completed');
        else if (idx === targetIdx) el.classList.add('active');
      });

      const fill = document.getElementById('stepperProgressFill');
      if (fill) {
        fill.style.width = `${(targetIdx / (stages.length - 1)) * 100}%`;
      }
    }

    async checkAvailableSlots() {
      const techId = this.bookingData ? this.bookingData.technician_id : null;
      const targetDate = document.getElementById('txtRescheduleDate')?.value;
      const locality = this.bookingData ? (this.bookingData.customer_area || 'Benz Circle') : 'Benz Circle';
      if (!techId || !targetDate) {
        this.showAlert('Load a valid booking and pick a target date first.', 'warning');
        return;
      }
      try {
        const resp = await fetch(
          `${this.apiBase}/scheduler/slots?technician_id=${encodeURIComponent(techId)}&date=${encodeURIComponent(targetDate)}&locality=${encodeURIComponent(locality)}`,
          { headers: authHeaders(), credentials: 'include' }
        );
        const payload = await resp.json();
        if (!resp.ok || !Array.isArray(payload.data)) throw new Error(payload.message || `HTTP ${resp.status}`);

        const openCount = payload.data.filter(s => s.is_available).length;
        const sel = document.getElementById('selRescheduleSlot');
        if (sel) {
          sel.innerHTML = payload.data.map(s => `
            <option value="${escapeHtml(s.slot_id)}" ${s.is_available ? '' : 'disabled'}>
              ${escapeHtml(s.label)} — ${s.is_available ? 'Available' : 'Booked'}
            </option>
          `).join('');
        }
        this.showAlert(`${openCount} of ${payload.data.length} slot(s) available on ${targetDate}.`, openCount > 0 ? 'info' : 'warning');
      } catch (err) {
        this.showAlert(`Failed to check slots: ${err.message}`, 'danger');
      }
    }

    async confirmReschedule() {
      const newDate = document.getElementById('txtRescheduleDate')?.value;
      const newSlot = document.getElementById('selRescheduleSlot')?.value;
      const reason = document.getElementById('txtScheduleReason')?.value?.trim();
      try {
        const resp = await fetch(`${this.apiBase}/bookings/${encodeURIComponent(this.bookingId)}/reschedule`, {
          method: 'POST',
          headers: authHeaders(),
          credentials: 'include',
          body: JSON.stringify({ booking_date: newDate, time_slot: newSlot, reason })
        });
        const payload = await resp.json();
        if (!resp.ok) throw new Error(payload.message || `HTTP ${resp.status}`);

        this.bookingData = payload.data;
        this.renderBookingSummary();
        await this.fetchTimeline();
        this.showAlert(`Rescheduled cleanly to ${this.bookingData.booking_date} (${this.bookingData.time_slot}).`, 'success');
      } catch (err) {
        this.showAlert(`Reschedule blocked: ${err.message}`, 'danger');
      }
    }

    async cancelBooking() {
      const reason = document.getElementById('txtScheduleReason')?.value?.trim() || 'Customer requested cancellation';
      try {
        const resp = await fetch(`${this.apiBase}/bookings/${encodeURIComponent(this.bookingId)}/cancel`, {
          method: 'POST',
          headers: authHeaders(),
          credentials: 'include',
          body: JSON.stringify({ reason })
        });
        const payload = await resp.json();
        if (!resp.ok) throw new Error(payload.message || `HTTP ${resp.status}`);

        this.bookingData = payload.data;
        this.renderBookingSummary();
        await this.fetchTimeline();
        this.showAlert('Booking cancelled and technician slot released.', 'warning');
      } catch (err) {
        this.showAlert(`Cancellation failed: ${err.message}`, 'danger');
      }
    }

    setupEventListeners() {
      document.getElementById('btnCheckSlotsAvailability')?.addEventListener('click', () => this.checkAvailableSlots());
      document.getElementById('btnConfirmReschedule')?.addEventListener('click', () => this.confirmReschedule());
      document.getElementById('btnCancelVisitBooking')?.addEventListener('click', () => this.cancelBooking());
    }
  }

  if (typeof document !== 'undefined') {
    document.addEventListener('DOMContentLoaded', () => {
      window.fcTracker = new BookingTracker();
    });
  }
})();
