/**
 * Customer Live Technician Selection & Doorstep Booking Flow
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

  let selectedTech = null;
  let customerProfile = null;

  async function initBookingPage() {
    const auth = await FixConnectApi.auth.requireAuth('CUSTOMER');
    if (!auth) return;

    const dateInput = document.getElementById('bDate');
    if (dateInput) {
      const todayStr = new Date().toISOString().split('T')[0];
      dateInput.value = todayStr;
      dateInput.min = todayStr;
    }

    const params = new URLSearchParams(window.location.search);
    const requestedTechId = params.get('techId');
    const savedCat = sessionStorage.getItem('FC_DIAGNOSIS_CAT');
    const savedQuery = sessionStorage.getItem('FC_DIAGNOSIS_QUERY');
    if (savedCat && document.getElementById('bCategory')) {
      document.getElementById('bCategory').value = savedCat;
    }
    if (savedQuery && document.getElementById('bProblem')) {
      document.getElementById('bProblem').value = savedQuery;
    }

    try {
      const profRes = await FixConnectApi.customer.getProfile();
      customerProfile = profRes?.data || auth.profile || {};
      if (customerProfile.address) document.getElementById('bAddress').value = customerProfile.address;
      if (customerProfile.area) document.getElementById('bArea').value = customerProfile.area;
      if (customerProfile.phone) document.getElementById('bPhone').value = customerProfile.phone;
    } catch (e) {
      console.warn('Could not prefill customer profile:', e);
    }

    try {
      const category = document.getElementById('bCategory')?.value || '';
      const area = customerProfile?.area || '';
      const qs = new URLSearchParams();
      if (category) qs.set('category', category);
      if (area) qs.set('area', area);

      const techRes = await FCAPI.get(`/technicians/search?${qs.toString()}`);
      const techs = techRes?.data?.technicians || techRes?.data || [];
      if (requestedTechId) {
        selectedTech = techs.find((t) => String(t.id) === String(requestedTechId)) || techs[0] || null;
      } else {
        selectedTech = techs[0] || null;
      }
      if (selectedTech) {
        document.getElementById('bTechName').textContent = selectedTech.name || `Technician #${selectedTech.id}`;
        document.getElementById('bTechSpecialty').textContent = `${selectedTech.specialty || 'Appliance Specialist'} • ${Number(selectedTech.rating || 5.0).toFixed(1)} ★`;
      }
    } catch (e) {
      console.warn('Technician lookup notice:', e);
    }
  }

  async function submitBooking(event) {
    event.preventDefault();
    const btn = event.target.querySelector('button[type="submit"]');
    if (btn) btn.disabled = true;

    try {
      const payload = {
        technician_id: selectedTech ? selectedTech.id : undefined,
        device_category: document.getElementById('bCategory').value,
        device_model: document.getElementById('bDeviceModel').value.trim(),
        problem_description: document.getElementById('bProblem').value.trim(),
        booking_date: document.getElementById('bDate').value,
        time_slot: document.getElementById('bTimeSlot').value,
        customer_address: document.getElementById('bAddress').value.trim(),
        address: document.getElementById('bAddress').value.trim(),
        customer_area: document.getElementById('bArea').value.trim(),
        area: document.getElementById('bArea').value.trim(),
        customer_pincode: customerProfile?.pincode || '520010',
        pincode: customerProfile?.pincode || '520010',
        customer_lat: customerProfile?.latitude || 16.5062,
        customer_lon: customerProfile?.longitude || 80.6480,
      };

      const res = await FixConnectApi.booking.create(payload);
      const created = res?.data || {};
      const bookingId = created.id || 'BOOKED';

      document.getElementById('confirmedBookingId').textContent = bookingId;
      document.getElementById('confirmedTechName').textContent = created.technician_name || (selectedTech?.name || 'Assigned Pro');
      document.getElementById('btnGoTrack').href = `track-booking.html?id=${encodeURIComponent(bookingId)}`;

      FCUtils.showToast(`Booking ${bookingId} confirmed at INR 0 fee!`, 'success');
      FCUtils.openModal('bookingConfirmedModal');
    } catch (err) {
      FCUtils.showToast(err.message || 'Unable to confirm booking', 'danger');
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    document.getElementById('bookingOrderForm')?.addEventListener('submit', submitBooking);
    initBookingPage();
  });
})();
