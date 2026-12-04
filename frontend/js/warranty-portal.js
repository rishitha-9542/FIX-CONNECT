/**
 * FIXCONNECT - 30-Day Post-Service Warranty Portal Controller (frontend/js/warranty-portal.js)
 * Enables customer self-service warranty lookup, repeat failure verification, and ₹0 revisit booking.
 * Connects strictly to persisted /api/warranty and /api/complaints endpoints.
 */

class WarrantyPortalController {
  constructor() {
    this.currentClaim = null;
    this.init();
  }

  init() {
    this.bindEvents();
    const urlParams = new URLSearchParams(window.location.search);
    const bookingId = urlParams.get('booking_id');
    if (bookingId) {
      const input = document.getElementById('warrantyBookingIdInput');
      if (input) input.value = bookingId;
      this.verifyWarranty(bookingId);
    }
  }

  _authHeaders() {
    const headers = {
      'Content-Type': 'application/json',
      'Accept': 'application/json'
    };
    if (typeof sessionStorage !== 'undefined') {
      const token = sessionStorage.getItem('fixconnect_access_token');
      if (token) {
        headers['Authorization'] = `Bearer ${token}`;
      }
    }
    return headers;
  }

  _escapeHtml(str) {
    return String(str ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  bindEvents() {
    const checkBtn = document.getElementById('warrantyCheckBtn');
    if (checkBtn) {
      checkBtn.addEventListener('click', () => {
        const bookingId = document.getElementById('warrantyBookingIdInput')?.value.trim();
        if (!bookingId) {
          this.renderError('Please enter a valid Booking ID (e.g. BK-1002).');
          return;
        }
        this.verifyWarranty(bookingId);
      });
    }

    const claimForm = document.getElementById('warrantyClaimForm');
    if (claimForm) {
      claimForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const bookingId = document.getElementById('warrantyBookingIdInput')?.value.trim();
        const desc = document.getElementById('claimDescriptionInput')?.value.trim();
        if (bookingId && desc) {
          this.submitWarrantyClaim(bookingId, desc);
        }
      });
    }
  }

  renderError(message) {
    const resultCard = document.getElementById('warrantyResultCard');
    if (!resultCard) return;
    resultCard.classList.remove('hidden');
    resultCard.innerHTML = `
      <div class="p-5 bg-rose-50 dark:bg-rose-900/20 rounded-2xl border border-rose-200 text-rose-700 text-sm">
        ${this._escapeHtml(message)}
      </div>
    `;
  }

  async verifyWarranty(bookingId) {
    const resultCard = document.getElementById('warrantyResultCard');
    if (!resultCard) return;

    resultCard.classList.remove('hidden');
    resultCard.innerHTML = `
      <div class="py-12 text-center text-slate-400">
        <div class="inline-block animate-spin w-8 h-8 border-4 border-primary-500 border-t-transparent rounded-full mb-3"></div>
        <p class="text-sm">Verifying 30-Day Guarantee coverage in database...</p>
      </div>
    `;

    try {
      const res = await fetch(`/api/warranty/status?completed_at=${encodeURIComponent(bookingId)}`, {
        method: 'GET',
        headers: this._authHeaders(),
        credentials: 'include'
      });
      const json = await res.json().catch(() => ({}));
      if (!res.ok || !json.data) {
        throw new Error(json.message || 'Unable to verify booking warranty status.');
      }
      if (json.data.found === false) {
        this.renderError(`Booking '${bookingId}' was not found in our records.`);
        return;
      }
      this.renderWarrantyResult(json.data);
    } catch (err) {
      this.renderError(err.message || 'Warranty lookup failed. Please try again.');
    }
  }

  renderWarrantyResult(data) {
    const resultCard = document.getElementById('warrantyResultCard');
    if (!resultCard) return;

    const isActive = Boolean(data.is_warranty_active || data.is_under_warranty);
    const daysElapsed = Number(data.days_elapsed || 0);
    const daysRemaining = Number(data.days_remaining || 0);
    const progressPercent = Math.min(100, Math.round((daysElapsed / 30) * 100));
    const bookingId = data.booking_id || '';

    resultCard.innerHTML = `
      <div class="p-6 bg-white dark:bg-slate-800 rounded-2xl border ${isActive ? 'border-emerald-500' : 'border-rose-300'} shadow-sm">
        <div class="flex items-center justify-between mb-4">
          <div class="flex items-center gap-2">
            <div>
              <h3 class="font-extrabold text-lg text-slate-900 dark:text-white">
                ${isActive ? 'Warranty Active & Covered' : 'Warranty Expired'}
              </h3>
              <p class="text-xs text-slate-400 font-mono">Booking ID: ${this._escapeHtml(bookingId)}</p>
            </div>
          </div>
          <span class="px-3 py-1 rounded-full text-xs font-bold ${isActive ? 'bg-emerald-500 text-white' : 'bg-rose-500 text-white'}">
            ${isActive ? `${daysRemaining} Days Remaining` : 'Expired'}
          </span>
        </div>

        <div class="my-4">
          <div class="flex justify-between text-xs text-slate-500 mb-1">
            <span>Coverage Timeline</span>
            <span>${daysElapsed} / 30 Days Elapsed</span>
          </div>
          <div class="w-full bg-slate-100 dark:bg-slate-700 h-2.5 rounded-full overflow-hidden">
            <div class="bg-emerald-500 h-full rounded-full transition-all duration-500" style="width: ${progressPercent}%"></div>
          </div>
        </div>

        <div class="grid grid-cols-2 gap-3 p-4 bg-slate-50 dark:bg-slate-900/50 rounded-xl text-xs border border-slate-100 dark:border-slate-800 mb-4">
          <div>
            <span class="text-slate-400 block">Re-Visit Inspection Fee:</span>
            <span class="font-bold text-emerald-600 text-sm">₹0 (Strict Guarantee)</span>
          </div>
          <div>
            <span class="text-slate-400 block">Re-Work Labor Charge:</span>
            <span class="font-bold text-emerald-600 text-sm">₹0 (Free Labor)</span>
          </div>
        </div>

        ${isActive ? `
        <div class="mt-4 pt-4 border-t border-slate-100 dark:border-slate-800">
          <h4 class="font-bold text-slate-900 dark:text-white text-sm mb-3">Has the same problem returned?</h4>
          <form id="claimSubmitForm" class="space-y-3">
            <div>
              <label class="text-xs text-slate-500 font-medium block mb-1">Describe the repeat issue:</label>
              <textarea id="claimDescriptionInput" rows="2" required placeholder="e.g. Low cooling returned again after 10 days..." class="w-full px-3 py-2 text-sm rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 focus:ring-2 focus:ring-primary-500"></textarea>
            </div>
            <button type="submit" class="w-full py-3 px-4 bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-sm rounded-xl transition shadow-sm">
              Authorize ₹0 Warranty Re-Visit
            </button>
          </form>
        </div>
        ` : `
        <div class="p-3 bg-slate-50 dark:bg-slate-900 rounded-xl text-xs text-slate-500">
          The 30-day warranty period for this repair has concluded. You may book a fresh standard inspection at ₹199 doorstep fee.
        </div>
        `}
      </div>
    `;

    const submitForm = document.getElementById('claimSubmitForm');
    if (submitForm) {
      submitForm.onsubmit = (e) => {
        e.preventDefault();
        const desc = document.getElementById('claimDescriptionInput')?.value.trim();
        if (desc) {
          this.submitWarrantyClaim(bookingId, desc);
        }
      };
    }
  }

  async submitWarrantyClaim(bookingId, description) {
    try {
      const res = await fetch('/api/complaints/repeat-problem', {
        method: 'POST',
        headers: this._authHeaders(),
        credentials: 'include',
        body: JSON.stringify({
          booking_id: bookingId,
          description: description
        })
      });
      const json = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(json.message || `Claim submission failed (${res.status})`);
      }

      if (typeof FCUtils !== 'undefined' && FCUtils.showToast) {
        FCUtils.showToast(`Warranty claim ${json.data?.claim_id || ''} registered at ₹0 charge.`, 'success');
      }
      await this.verifyWarranty(bookingId);
    } catch (err) {
      this.renderError(err.message || 'Unable to submit warranty claim.');
    }
  }
}

document.addEventListener('DOMContentLoaded', () => {
  window.fcWarrantyPortal = new WarrantyPortalController();
});
