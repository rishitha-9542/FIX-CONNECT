/**
 * FIXCONNECT - Admin Dispute Arbitration Cockpit (frontend/js/dispute-arbitration.js)
 * Connects to persisted /api/disputes REST endpoints for live case triage,
 * evidence inspection, mediation messages, and binding arbitration rulings.
 */

class DisputeArbitrationController {
  constructor() {
    this.disputes = [];
    this.activeDisputeId = null;
    this.init();
  }

  async init() {
    this.bindEvents();
    await this.loadDisputes();
  }

  bindEvents() {
    const filterSelect = document.getElementById('disputeStatusFilter');
    if (filterSelect) {
      filterSelect.addEventListener('change', (e) => {
        this.renderDisputesTable(e.target.value);
      });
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

  async loadDisputes() {
    const tbody = document.getElementById('disputesTableBody');
    if (tbody) {
      tbody.innerHTML = `
        <tr>
          <td colspan="7" class="p-6 text-center text-slate-400 text-sm">
            Loading persisted dispute cases...
          </td>
        </tr>
      `;
    }

    try {
      const response = await fetch('/api/disputes', {
        method: 'GET',
        headers: this._authHeaders(),
        credentials: 'include'
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(payload.message || `Failed to load disputes (${response.status})`);
      }
      this.disputes = Array.isArray(payload.data) ? payload.data : [];
      this.renderDisputesTable();
    } catch (err) {
      if (tbody) {
        tbody.innerHTML = `
          <tr>
            <td colspan="7" class="p-6 text-center text-rose-500 text-sm">
              Unable to load disputes: ${this._escapeHtml(err.message)}
            </td>
          </tr>
        `;
      }
    }
  }

  _escapeHtml(str) {
    return String(str ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  renderDisputesTable(statusFilter = 'ALL') {
    const tbody = document.getElementById('disputesTableBody');
    if (!tbody) return;

    const filtered = this.disputes.filter(
      (d) => statusFilter === 'ALL' || d.status === statusFilter
    );

    if (filtered.length === 0) {
      tbody.innerHTML = `
        <tr>
          <td colspan="7" class="p-6 text-center text-slate-400 text-sm">
            No dispute records found for filter "${this._escapeHtml(statusFilter)}".
          </td>
        </tr>
      `;
      return;
    }

    tbody.innerHTML = filtered.map((d) => {
      const id = d.dispute_id || d.id;
      const status = d.status || 'FILED';
      const statusColor = status === 'FILED' || status === 'OPEN'
        ? 'bg-amber-100 text-amber-800'
        : (status === 'UNDER_MEDIATION' || status === 'INVESTIGATING'
          ? 'bg-blue-100 text-blue-800'
          : 'bg-emerald-100 text-emerald-800');
      const claimed = Number(d.claimed_amount || 0).toFixed(2);

      return `
        <tr class="hover:bg-slate-50 dark:hover:bg-slate-800/50 transition cursor-pointer border-b border-slate-100 dark:border-slate-800" onclick="window.fcDisputes.selectDispute('${this._escapeHtml(id)}')">
          <td class="p-4 font-mono font-bold text-xs text-primary-600">${this._escapeHtml(id)}</td>
          <td class="p-4">
            <div class="font-bold text-sm text-slate-900 dark:text-white">Customer #${this._escapeHtml(d.customer_id)}</div>
            <div class="text-xs text-slate-400 font-mono">${this._escapeHtml(d.booking_id)}</div>
          </td>
          <td class="p-4 text-sm font-medium text-slate-700 dark:text-slate-300">Tech #${this._escapeHtml(d.technician_id ?? 'N/A')}</td>
          <td class="p-4">
            <span class="text-xs font-semibold px-2.5 py-1 rounded-md bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
              ${this._escapeHtml(d.dispute_type)}
            </span>
          </td>
          <td class="p-4 font-bold text-sm text-slate-900 dark:text-white">₹${claimed}</td>
          <td class="p-4">
            <span class="text-xs font-bold px-2.5 py-1 rounded-full ${statusColor}">
              ${this._escapeHtml(status)}
            </span>
          </td>
          <td class="p-4 text-right">
            <button class="px-3 py-1.5 bg-primary-50 text-primary-600 hover:bg-primary-100 font-bold text-xs rounded-lg transition">
              Arbitrate
            </button>
          </td>
        </tr>
      `;
    }).join('');
  }

  async selectDispute(disputeId) {
    this.activeDisputeId = disputeId;
    const panel = document.getElementById('disputeArbitrationPanel');
    if (!panel) return;

    let d = this.disputes.find((item) => (item.dispute_id || item.id) === disputeId);
    try {
      const response = await fetch(`/api/disputes/${encodeURIComponent(disputeId)}`, {
        method: 'GET',
        headers: this._authHeaders(),
        credentials: 'include'
      });
      if (response.ok) {
        const json = await response.json();
        if (json && json.data) {
          d = json.data;
        }
      }
    } catch (err) {
      console.warn('[DisputeArbitration] Detail refresh failed:', err.message);
    }
    if (!d) return;

    const evidenceItems = Array.isArray(d.evidence) ? d.evidence : [];
    const claimed = Number(d.claimed_amount || 0).toFixed(2);
    const id = d.dispute_id || d.id;

    panel.classList.remove('hidden');
    panel.innerHTML = `
      <div class="p-6 bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 shadow-lg">
        <div class="flex items-center justify-between pb-4 border-b border-slate-100 dark:border-slate-800 mb-4">
          <div>
            <span class="text-xs font-bold text-primary-600 font-mono">${this._escapeHtml(id)} / ${this._escapeHtml(d.booking_id)}</span>
            <h3 class="text-lg font-extrabold text-slate-900 dark:text-white">${this._escapeHtml(d.title || 'Case Arbitration Review')}</h3>
          </div>
          <span class="px-3 py-1 bg-amber-100 text-amber-800 font-bold text-xs rounded-full">
            Claimed: ₹${claimed}
          </span>
        </div>

        <div class="grid grid-cols-2 gap-4 text-xs mb-4 p-4 bg-slate-50 dark:bg-slate-900/50 rounded-xl">
          <div>
            <span class="text-slate-400 block">Complainant:</span>
            <strong class="text-slate-800 dark:text-slate-200">Customer #${this._escapeHtml(d.customer_id)}</strong>
          </div>
          <div>
            <span class="text-slate-400 block">Respondent:</span>
            <strong class="text-slate-800 dark:text-slate-200">Technician #${this._escapeHtml(d.technician_id ?? 'N/A')}</strong>
          </div>
          <div class="col-span-2">
            <span class="text-slate-400 block">Dispute Narrative:</span>
            <p class="text-slate-700 dark:text-slate-300 mt-1 italic">${this._escapeHtml(d.description)}</p>
          </div>
        </div>

        <div class="mb-4">
          <h4 class="text-xs font-bold uppercase tracking-wider text-slate-400 mb-2">Attached Evidence (${evidenceItems.length})</h4>
          <div class="flex flex-wrap gap-3">
            ${evidenceItems.length ? evidenceItems.map((ev) => `
              <div class="p-2 border border-slate-200 dark:border-slate-700 rounded-xl text-xs flex items-center gap-2">
                <span class="font-medium text-slate-700 dark:text-slate-300">${this._escapeHtml(ev.title || ev.evidence_type)}</span>
              </div>
            `).join('') : '<span class="text-xs text-slate-400">No evidence files attached yet.</span>'}
          </div>
        </div>

        <div class="pt-4 border-t border-slate-100 dark:border-slate-800">
          <h4 class="text-xs font-bold uppercase tracking-wider text-slate-400 mb-3">Arbitration Ruling Decision</h4>
          <div class="grid grid-cols-3 gap-3">
            <button onclick="window.fcDisputes.resolveRuling('FULL_REFUND', ${Number(d.claimed_amount || 0)}, 10)" class="py-2.5 px-3 bg-rose-600 hover:bg-rose-700 text-white font-bold text-xs rounded-xl transition">
              100% Refund Customer
            </button>
            <button onclick="window.fcDisputes.resolveRuling('SPLIT_50_50', ${Number(d.claimed_amount || 0) * 0.5}, 5)" class="py-2.5 px-3 bg-amber-600 hover:bg-amber-700 text-white font-bold text-xs rounded-xl transition">
              50 / 50 Mediation Split
            </button>
            <button onclick="window.fcDisputes.resolveRuling('RELEASE_TO_TECH', 0, 0)" class="py-2.5 px-3 bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs rounded-xl transition">
              Release to Technician
            </button>
          </div>
        </div>
      </div>
    `;
  }

  async resolveRuling(rulingType, refundAmount = 0, penaltyPoints = 0) {
    if (!this.activeDisputeId) return;

    try {
      const response = await fetch(`/api/disputes/${encodeURIComponent(this.activeDisputeId)}/resolve`, {
        method: 'POST',
        headers: this._authHeaders(),
        credentials: 'include',
        body: JSON.stringify({
          decision: rulingType,
          refund_customer_amount: refundAmount,
          technician_penalty_points: penaltyPoints,
          arbitration_notes: `Arbitration ruling '${rulingType}' applied via Admin Console.`
        })
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(payload.message || `Resolution failed (${response.status})`);
      }

      if (typeof FCUtils !== 'undefined' && FCUtils.showToast) {
        FCUtils.showToast(`Arbitration ruling '${rulingType}' committed.`, 'success');
      }
      await this.loadDisputes();
      document.getElementById('disputeArbitrationPanel')?.classList.add('hidden');
    } catch (err) {
      if (typeof FCUtils !== 'undefined' && FCUtils.showToast) {
        FCUtils.showToast(err.message, 'danger');
      }
    }
  }
}

document.addEventListener('DOMContentLoaded', () => {
  window.fcDisputes = new DisputeArbitrationController();
});
