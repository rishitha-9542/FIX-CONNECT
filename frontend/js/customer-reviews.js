/**
 * Customer Reviews & Ratings Controller (API-backed via /api/reviews)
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

  let currentRating = 5;

  function setStar(n) {
    currentRating = Number(n) || 5;
    document.querySelectorAll('#starContainer i').forEach((s, idx) => {
      s.className = idx < currentRating ? 'bi bi-star-fill' : 'bi bi-star';
    });
    const labels = [
      '',
      '1.0 - Poor Experience',
      '2.0 - Below Average',
      '3.0 - Average Service',
      '4.0 - Good Experience',
      '5.0 - Excellent Service',
    ];
    const lbl = document.getElementById('starLabel');
    if (lbl) lbl.textContent = labels[currentRating] || labels[5];
  }

  async function loadReviewPortfolio() {
    const select = document.getElementById('revBookingSelect');
    const listEl = document.getElementById('pastReviewsList');
    const auth = await FixConnectApi.auth.requireAuth('CUSTOMER');
    if (!auth) return;

    try {
      const res = await FCAPI.get('/reviews/my-reviews');
      const data = res?.data || {};
      const eligible = data.eligible_bookings || [];
      const reviews = data.reviews || [];

      if (select) {
        if (!eligible.length) {
          select.innerHTML = '<option value="">No completed bookings awaiting review</option>';
        } else {
          select.innerHTML = eligible.map((b) => `
            <option value="${esc(b.booking_id)}">${esc(b.booking_id)} — ${esc(b.technician_name)} (${esc(b.device_category)})</option>
          `).join('');
        }
      }

      if (listEl) {
        if (!reviews.length) {
          listEl.innerHTML = '<div class="text-muted small">You have not submitted any reviews yet.</div>';
        } else {
          listEl.innerHTML = reviews.map((r) => `
            <div class="p-3 bg-light rounded border">
              <div class="d-flex justify-content-between align-items-center mb-1">
                <strong class="text-dark small">${esc(r.technician_name)} (${esc(r.device_category)})</strong>
                <span class="badge bg-warning text-dark">${esc(r.rating)} / 5 ★</span>
              </div>
              <p class="small text-secondary mb-1">${esc(r.comment || 'Verified feedback submitted')}</p>
              <span class="text-muted" style="font-size:0.75rem;">Verified Job ${esc(r.booking_id)}</span>
            </div>
          `).join('');
        }
      }
    } catch (err) {
      if (listEl) listEl.innerHTML = `<div class="text-danger small">${esc(err.message || 'Failed to load reviews')}</div>`;
    }
  }

  async function submitReview(event) {
    event.preventDefault();
    const bookingId = document.getElementById('revBookingSelect')?.value;
    if (!bookingId) {
      FCUtils.showToast('Please select a completed booking to review.', 'warning');
      return;
    }

    const payload = {
      booking_id: bookingId,
      rating: currentRating,
      service_quality: Number(document.getElementById('sqRange')?.value || 5),
      behavior: Number(document.getElementById('bhRange')?.value || 5),
      timeliness: Number(document.getElementById('tmRange')?.value || 5),
      comment: document.getElementById('revComment').value.trim(),
    };

    try {
      await FixConnectApi.review.submit(payload);
      FCUtils.showToast('Review saved cleanly to database and technician rating updated.', 'success');
      document.getElementById('revComment').value = '';
      await loadReviewPortfolio();
    } catch (err) {
      FCUtils.showToast(err.message || 'Unable to submit review', 'danger');
    }
  }

  document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('#starContainer i').forEach((starEl, idx) => {
      starEl.addEventListener('click', () => setStar(idx + 1));
    });
    document.getElementById('sqRange')?.addEventListener('input', (e) => {
      document.getElementById('sqVal').textContent = `${e.target.value} / 5`;
    });
    document.getElementById('bhRange')?.addEventListener('input', (e) => {
      document.getElementById('bhVal').textContent = `${e.target.value} / 5`;
    });
    document.getElementById('tmRange')?.addEventListener('input', (e) => {
      document.getElementById('tmVal').textContent = `${e.target.value} / 5`;
    });
    document.getElementById('reviewForm')?.addEventListener('submit', submitReview);
    loadReviewPortfolio();
  });
})();
