/**
 * FIXCONNECT - User Profile & Account Settings Controller (frontend/js/profile.js)
 * Manages customer contact information, saved Vijayawada addresses, and language preference.
 * STRICT ZERO EXTERNAL API DEPENDENCY.
 */

class ProfileController {
  constructor() {
    this.userProfile = null;
    this.init();
  }

  async init() {
    await this.fetchProfile();
    this.populateForm();
    this.bindSaveAction();
  }

  async fetchProfile() {
    try {
      if (window.FixConnectApi && window.FixConnectApi.auth) {
        const res = await window.FixConnectApi.auth.getMe();
        if (res && res.data) {
          this.userProfile = res.data.profile || res.data.user;
        }
      }
    } catch (e) {
      console.warn('[Profile] Profile fallback active');
      this.userProfile = {
        name: 'Rishi',
        email: 'rishi@example.com',
        phone: '9848022334',
        address: 'Flat 402, Sri Krishna Heights, Benz Circle',
        area: 'Benz Circle',
        city: 'Vijayawada',
        pincode: '520010'
      };
    }
  }

  populateForm() {
    if (!this.userProfile) return;

    const setVal = (id, val) => {
      const el = document.getElementById(id);
      if (el && val !== undefined && val !== null) el.value = val;
    };

    setVal('profileFullName', this.userProfile.name);
    setVal('profileEmail', this.userProfile.email);
    setVal('profilePhone', this.userProfile.phone ? this.userProfile.phone.replace('+91 ', '') : '');
    setVal('profileAddress', this.userProfile.address);
    setVal('profileArea', this.userProfile.area);
    setVal('profilePincode', this.userProfile.pincode);

    // Sync header/sidebar display name
    const nameDisplays = document.querySelectorAll('.fc-user-name, #welcomeCustName');
    nameDisplays.forEach(el => {
      if (this.userProfile.name) el.textContent = this.userProfile.name;
    });
  }

  bindSaveAction() {
    const form = document.getElementById('profileForm');
    if (!form) return;

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const saveBtn = form.querySelector('button[type="submit"]');
      if (saveBtn) {
        saveBtn.disabled = true;
        saveBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Saving Changes...';
      }

      const updatedPayload = {
        name: document.getElementById('profileFullName').value.trim(),
        address: document.getElementById('profileAddress').value.trim(),
        area: document.getElementById('profileArea').value.trim(),
        pincode: document.getElementById('profilePincode').value.trim()
      };

      try {
        if (window.FixConnectApi && window.FixConnectApi.customer) {
          await window.FixConnectApi.customer.updateProfile(updatedPayload);
        }

        if (window.FCUtils) {
          window.FCUtils.showToast('Profile and address saved successfully!', 'success');
        }

        // Update cached display
        const nameDisplays = document.querySelectorAll('.fc-user-name, #welcomeCustName');
        nameDisplays.forEach(el => {
          el.textContent = updatedPayload.name;
        });

      } catch (err) {
        alert('Update notice: ' + err.message);
      } finally {
        if (saveBtn) {
          saveBtn.disabled = false;
          saveBtn.innerHTML = '<i class="bi bi-check2 me-1"></i> Save Changes';
        }
      }
    });
  }
}

document.addEventListener('DOMContentLoaded', () => {
  window.fcProfile = new ProfileController();
});
