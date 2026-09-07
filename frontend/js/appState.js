/**
 * FIXCONNECT - LocalStorage State Manager (appState.js)
 * Enables reactive data persistence across pages in Phase 1 without a backend.
 * Provides easy CRUD for bookings, technicians, complaints, estimates & notifications.
 */

class AppStateManager {
  constructor() {
    this.STORAGE_KEY = 'FIXCONNECT_APP_STATE_V1';
    this.init();
  }

  init() {
    const existing = localStorage.getItem(this.STORAGE_KEY);
    if (!existing) {
      this.resetToDefaults();
    }
  }

  getState() {
    try {
      const data = localStorage.getItem(this.STORAGE_KEY);
      return data ? JSON.parse(data) : this.resetToDefaults();
    } catch (e) {
      console.error('Error parsing FixConnect state from localStorage:', e);
      return this.resetToDefaults();
    }
  }

  saveState(state) {
    localStorage.setItem(this.STORAGE_KEY, JSON.stringify(state));
    window.dispatchEvent(new CustomEvent('fc:state_changed', { detail: state }));
  }

  resetToDefaults() {
    const defaultData = JSON.parse(JSON.stringify(window.FC_MOCK_DATA || {}));
    localStorage.setItem(this.STORAGE_KEY, JSON.stringify(defaultData));
    window.dispatchEvent(new CustomEvent('fc:state_changed', { detail: defaultData }));
    return defaultData;
  }

  // Bookings CRUD
  getBookings() {
    return this.getState().bookings || [];
  }

  getBooking(id) {
    return this.getBookings().find(b => b.id === id);
  }

  createBooking(bookingData) {
    const state = this.getState();
    const newId = 'BK-' + Math.floor(1000 + Math.random() * 9000);
    const booking = {
      id: newId,
      customerId: state.currentUser.customer.id,
      customerName: state.currentUser.customer.name,
      customerPhone: state.currentUser.customer.phone,
      customerAddress: bookingData.address || state.currentUser.customer.address,
      technicianId: bookingData.technicianId,
      technicianName: bookingData.technicianName,
      technicianPhone: bookingData.technicianPhone || '+91 98490 55667',
      technicianAvatar: bookingData.technicianAvatar,
      category: bookingData.category,
      deviceModel: bookingData.deviceModel || 'Customer Device',
      problem: bookingData.problem,
      bookingDate: bookingData.date || new Date().toISOString().split('T')[0],
      timeSlot: bookingData.timeSlot || '10:00 AM - 12:00 PM',
      bookingFee: 0, // Enforce ₹0 booking fee
      status: 'booked',
      statusText: 'Booked - Awaiting Technician Confirmation',
      timeline: [
        { stage: 'booked', label: 'Booked', date: 'Just now', completed: true, current: true },
        { stage: 'accepted', label: 'Accepted', date: 'Upcoming', completed: false },
        { stage: 'ontheway', label: 'On the Way', date: 'Upcoming', completed: false },
        { stage: 'arrived', label: 'Arrived', date: 'Upcoming', completed: false },
        { stage: 'inspection', label: 'Inspection', date: 'Upcoming', completed: false },
        { stage: 'estimate_given', label: 'Estimate Given', date: 'Upcoming', completed: false },
        { stage: 'approval', label: 'Waiting Approval', date: 'Upcoming', completed: false },
        { stage: 'repair_approved', label: 'Repair Approved', date: 'Upcoming', completed: false },
        { stage: 'in_progress', label: 'Repair in Progress', date: 'Upcoming', completed: false },
        { stage: 'completed', label: 'Completed', date: 'Upcoming', completed: false }
      ],
      estimate: {
        partsCost: 0,
        laborCost: 0,
        inspectionFee: 199,
        totalEstimate: 199
      },
      payment: {
        status: 'pending',
        inspectionFee: 199,
        repairAmount: 0
      }
    };

    state.bookings.unshift(booking);
    
    // Add notification
    state.notifications.unshift({
      id: 'notif-' + Date.now(),
      title: 'Booking Confirmed (' + newId + ')',
      message: `Your booking for ${booking.category} with ${booking.technicianName} was placed with ₹0 booking fee.`,
      time: 'Just now',
      type: 'booking',
      icon: 'bi-calendar-check',
      read: false,
      link: '../customer/track-booking.html?id=' + newId
    });

    this.saveState(state);
    return booking;
  }

  updateBookingStatus(id, newStatus, extraData = {}) {
    const state = this.getState();
    const index = state.bookings.findIndex(b => b.id === id);
    if (index === -1) return null;

    const b = state.bookings[index];
    b.status = newStatus;

    // Status textual mapping
    const statusLabels = {
      booked: 'Booked - Awaiting Confirmation',
      accepted: 'Accepted by Technician',
      ontheway: 'Technician On the Way',
      arrived: 'Technician Arrived',
      inspection: 'Inspection in Progress',
      estimate_given: 'Estimate Given - Pending Customer Approval',
      repair_approved: 'Repair Approved by Customer',
      in_progress: 'Repair in Progress',
      completed: 'Repair Completed Successfully',
      deferred: 'Repair Deferred - Inspection Fee Paid',
      cancelled: 'Booking Cancelled'
    };

    b.statusText = statusLabels[newStatus] || newStatus;

    // Mark stages completed in timeline
    const stageOrder = ['booked', 'accepted', 'ontheway', 'arrived', 'inspection', 'estimate_given', 'approval', 'repair_approved', 'in_progress', 'completed'];
    const currentIdx = stageOrder.indexOf(newStatus === 'deferred' ? 'completed' : newStatus);

    if (currentIdx !== -1 && b.timeline) {
      b.timeline.forEach((step, idx) => {
        if (idx <= currentIdx) {
          step.completed = true;
          step.current = (idx === currentIdx);
        } else {
          step.completed = false;
          step.current = false;
        }
      });
    }

    // Merge extra data (estimate, inspection details, notes)
    Object.assign(b, extraData);

    state.bookings[index] = b;
    this.saveState(state);
    return b;
  }

  // Technicians
  getTechnicians() {
    return this.getState().technicians || [];
  }

  getTechnician(id) {
    return this.getTechnicians().find(t => t.id === id);
  }

  updateTechnician(id, partial) {
    const state = this.getState();
    const idx = state.technicians.findIndex(t => t.id === id);
    if (idx !== -1) {
      state.technicians[idx] = { ...state.technicians[idx], ...partial };
      this.saveState(state);
      return state.technicians[idx];
    }
    return null;
  }

  // Complaints
  getComplaints() {
    return this.getState().complaints || [];
  }

  addComplaint(complaint) {
    const state = this.getState();
    const newId = 'CMP-2026-00' + (state.complaints.length + 1);
    const newComplaint = {
      id: newId,
      customerId: state.currentUser.customer.id,
      customerName: state.currentUser.customer.name,
      filedDate: new Date().toISOString().split('T')[0],
      status: 'Under Investigation',
      statusClass: 'warning',
      adminResponse: 'Your complaint has been submitted to the FixConnect Grievance Desk. An operations officer is reviewing the technician report.',
      ...complaint
    };
    state.complaints.unshift(newComplaint);
    this.saveState(state);
    return newComplaint;
  }

  // Notifications
  getNotifications() {
    return this.getState().notifications || [];
  }

  markNotificationRead(id) {
    const state = this.getState();
    const notif = state.notifications.find(n => n.id === id);
    if (notif) {
      notif.read = true;
      this.saveState(state);
    }
  }

  markAllNotificationsRead() {
    const state = this.getState();
    state.notifications.forEach(n => n.read = true);
    this.saveState(state);
  }

  // ========================================================================
  // Phase 2 Backend Integration Bridges
  // ========================================================================

  async createBookingWithBackend(bookingData) {
    if (window.FixConnectApi) {
      try {
        const res = await window.FixConnectApi.bookings.create({
          technician_id: bookingData.technicianId ? parseInt(String(bookingData.technicianId).replace('tech-', '')) : 1,
          device_category: bookingData.category || 'Washing Machine',
          device_brand: bookingData.brand || 'LG',
          device_model: bookingData.deviceModel || 'Appliance',
          problem_description: bookingData.problem || 'Diagnostic inspection requested',
          booking_date: bookingData.date || new Date().toISOString().split('T')[0],
          time_slot: bookingData.timeSlot && bookingData.timeSlot.includes('Afternoon') ? 'AFTERNOON' : (bookingData.timeSlot && bookingData.timeSlot.includes('Evening') ? 'EVENING' : 'MORNING'),
          address: bookingData.address || 'Benz Circle, Vijayawada',
          area: bookingData.area || 'Benz Circle',
          pincode: bookingData.pincode || '520010',
          latitude: bookingData.lat || 16.5062,
          longitude: bookingData.lon || 80.6480
        });
        if (res && res.data) {
          // Sync local storage with backend booking
          const b = this.createBooking(bookingData);
          b.id = res.data.id;
          this.saveState(this.getState());
          return res.data;
        }
      } catch (err) {
        console.warn('[FixConnect] Backend booking creation notice, falling back to local store:', err.message);
      }
    }
    return this.createBooking(bookingData);
  }

  async updateBookingStatusWithBackend(bookingId, newStatus, extraData = {}) {
    if (window.FixConnectApi) {
      try {
        const statusMap = {
          'accepted': 'ACCEPTED',
          'ontheway': 'ON_THE_WAY',
          'arrived': 'ARRIVED',
          'inspection': 'INSPECTION_STARTED',
          'estimate_given': 'ESTIMATE_GIVEN',
          'repair_approved': 'REPAIR_APPROVED',
          'in_progress': 'REPAIR_IN_PROGRESS',
          'completed': 'COMPLETED',
          'deferred': 'REPAIR_DEFERRED',
          'cancelled': 'CANCELLED'
        };
        const backendStatus = statusMap[newStatus] || newStatus.toUpperCase();
        await window.FixConnectApi.bookings.updateStatus(bookingId, backendStatus, extraData.notes || '');
      } catch (err) {
        console.warn('[FixConnect] Backend status sync notice:', err.message);
      }
    }
    return this.updateBookingStatus(bookingId, newStatus, extraData);
  }

  async processPaymentWithBackend(bookingId, method = 'UPI_SIMULATION') {
    if (window.FixConnectApi) {
      try {
        const res = await window.FixConnectApi.payments.pay(bookingId, method);
        if (res && res.data) {
          return res.data;
        }
      } catch (err) {
        console.warn('[FixConnect] Backend payment notice:', err.message);
      }
    }
    return { transaction_id: 'TXN-FC-' + Math.floor(100000 + Math.random() * 900000), status: 'COMPLETED' };
  }

  async submitComplaintWithBackend(complaintData) {
    if (window.FixConnectApi) {
      try {
        const res = await window.FixConnectApi.complaints.create(complaintData);
        if (res && res.data) {
          this.addComplaint(complaintData);
          return res.data;
        }
      } catch (err) {
        console.warn('[FixConnect] Backend complaint notice:', err.message);
      }
    }
    return this.addComplaint(complaintData);
  }
}

window.appState = new AppStateManager();
