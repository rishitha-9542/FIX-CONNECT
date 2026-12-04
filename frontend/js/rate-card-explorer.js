/**
 * FixConnect - Transparent Labor Rate Card & Quotation Calculator
 * Fetches statutory SAC 998717 labor rate cards from /api/pricing/rate-cards,
 * computes itemized GST quotes via /api/pricing/quote, and enforces the
 * 30-Day Free Revisit Guarantee.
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

    class RateCardExplorerController {
        constructor() {
            this.apiBase = resolveApiBaseUrl();
            this.currentCategory = 'AIR_CONDITIONER';
            this.rateCards = {};
            this.selectedItems = [];
            this.isWarrantyActive = false;
            this.searchTerm = '';
            this.quoteRequestCounter = 0;
            this.init();
        }

        async init() {
            this.bindEvents();
            await this.loadRateCards();
            await this.updateQuotationSummary();
        }

        bindEvents() {
            const tabs = document.querySelectorAll('.rate-tab-btn');
            tabs.forEach(tab => {
                tab.addEventListener('click', (e) => {
                    tabs.forEach(t => t.classList.remove('active'));
                    e.currentTarget.classList.add('active');
                    this.currentCategory = e.currentTarget.getAttribute('data-category');
                    this.renderServicesList();
                });
            });

            const searchInput = document.getElementById('rateCardSearch');
            if (searchInput) {
                searchInput.addEventListener('input', (e) => {
                    this.searchTerm = e.target.value || '';
                    this.filterServices(this.searchTerm);
                });
            }

            const warrantyCheck = document.getElementById('chkRateCardWarranty');
            if (warrantyCheck) {
                warrantyCheck.addEventListener('change', (e) => {
                    this.isWarrantyActive = Boolean(e.target.checked);
                    this.updateQuotationSummary();
                });
            }

            const printBtn = document.getElementById('btnPrintQuotation');
            if (printBtn) {
                printBtn.addEventListener('click', () => window.print());
            }
        }

        async loadRateCards() {
            const container = document.getElementById('rateCardItemsContainer');
            if (container) {
                container.innerHTML = '<div class="text-muted py-4 text-center">Loading statutory SAC 998717 rate cards...</div>';
            }

            try {
                const resp = await fetch(`${this.apiBase}/pricing/rate-cards`, {
                    headers: { 'Accept': 'application/json' },
                    credentials: 'include'
                });
                const payload = await resp.json();
                if (!resp.ok || !payload.data || !payload.data.rate_cards) {
                    throw new Error(payload.message || `HTTP ${resp.status}`);
                }
                this.rateCards = payload.data.rate_cards;
                if (!this.rateCards[this.currentCategory] && payload.data.categories && payload.data.categories.length) {
                    this.currentCategory = payload.data.categories[0];
                }
                this.renderServicesList();
            } catch (err) {
                if (container) {
                    container.innerHTML = `<div class="alert alert-warning mb-0">Unable to load live rate cards (${escapeHtml(err.message)}). Verify backend server is running.</div>`;
                }
            }
        }

        renderServicesList() {
            const container = document.getElementById('rateCardItemsContainer');
            if (!container) return;

            const items = this.rateCards[this.currentCategory] || [];
            container.innerHTML = '';

            if (!items.length) {
                container.innerHTML = '<div class="text-muted py-3 text-center">No standard rate-card items found for this category.</div>';
                return;
            }

            items.forEach(item => {
                const card = document.createElement('div');
                card.className = 'rate-card-row';
                card.style.cssText = 'display:flex; justify-content:space-between; align-items:center; padding:12px 16px; border-bottom:1px solid #e2e8f0;';

                const isSelected = this.selectedItems.some(i => i.code === item.code && i.category === this.currentCategory);
                const durationLabel = item.time || (item.time_mins ? `${item.time_mins} mins` : '45 mins');
                const desc = item.desc || item.description || '';

                card.innerHTML = `
                    <div style="flex:1;">
                        <div style="display:flex; align-items:center; gap:8px;">
                            <span style="font-weight:600; color:#0f172a;">${escapeHtml(item.name)}</span>
                            <span style="font-size:0.75rem; background:#f1f5f9; color:#64748b; padding:2px 6px; border-radius:4px;">⏱️ ${escapeHtml(durationLabel)}</span>
                        </div>
                        <div style="font-size:0.85rem; color:#64748b; margin-top:2px;">${escapeHtml(desc)}</div>
                    </div>
                    <div style="display:flex; align-items:center; gap:16px;">
                        <div style="font-weight:700; color:#2563eb; font-size:1.1rem;">₹${Number(item.labor || 0).toFixed(0)}</div>
                        <button class="btn btn-sm ${isSelected ? 'btn-danger' : 'btn-outline-primary'}" data-code="${escapeHtml(item.code)}">
                            ${isSelected ? 'Remove' : '+ Add'}
                        </button>
                    </div>
                `;

                const btn = card.querySelector('button');
                btn.addEventListener('click', () => {
                    this.toggleItemSelection(item);
                });

                container.appendChild(card);
            });

            if (this.searchTerm) {
                this.filterServices(this.searchTerm);
            }
        }

        filterServices(term) {
            const clean = String(term || '').toLowerCase().trim();
            const rows = document.querySelectorAll('.rate-card-row');
            rows.forEach(row => {
                const text = row.textContent.toLowerCase();
                row.style.display = text.includes(clean) ? 'flex' : 'none';
            });
        }

        toggleItemSelection(item) {
            const idx = this.selectedItems.findIndex(
                i => i.code === item.code && i.category === this.currentCategory
            );
            if (idx >= 0) {
                this.selectedItems.splice(idx, 1);
            } else {
                this.selectedItems.push({
                    category: this.currentCategory,
                    code: item.code,
                    name: item.name,
                    labor: Number(item.labor || 0)
                });
            }
            this.renderServicesList();
            this.updateQuotationSummary();
        }

        applySummaryValues(laborTotal, cgst, sgst, grandTotal) {
            const elLabor = document.getElementById('quoteLaborTotal');
            const elCgst = document.getElementById('quoteCgst');
            const elSgst = document.getElementById('quoteSgst');
            const elGrand = document.getElementById('quoteGrandTotal');
            const elWarrantyBadge = document.getElementById('quoteWarrantyBadge');

            if (elLabor) elLabor.textContent = `₹${Number(laborTotal).toFixed(2)}`;
            if (elCgst) elCgst.textContent = `₹${Number(cgst).toFixed(2)}`;
            if (elSgst) elSgst.textContent = `₹${Number(sgst).toFixed(2)}`;
            if (elGrand) elGrand.textContent = `₹${Number(grandTotal).toFixed(2)}`;

            if (elWarrantyBadge) {
                elWarrantyBadge.style.display = this.isWarrantyActive ? 'block' : 'none';
            }
        }

        async updateQuotationSummary() {
            const requestId = ++this.quoteRequestCounter;

            if (!this.selectedItems.length) {
                this.applySummaryValues(0, 0, 0, 0);
                return;
            }

            try {
                const resp = await fetch(`${this.apiBase}/pricing/quote`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'Accept': 'application/json'
                    },
                    credentials: 'include',
                    body: JSON.stringify({
                        appliance_type: this.currentCategory,
                        tasks: this.selectedItems.map(i => ({ category: i.category, code: i.code })),
                        is_warranty_revisit: this.isWarrantyActive
                    })
                });
                const payload = await resp.json();
                if (requestId !== this.quoteRequestCounter) return;
                if (!resp.ok || !payload.data || !payload.data.breakdown) {
                    throw new Error(payload.message || `HTTP ${resp.status}`);
                }
                const b = payload.data.breakdown;
                this.applySummaryValues(
                    b.labor_charges,
                    b.cgst_9_percent,
                    b.sgst_9_percent,
                    b.grand_total
                );
            } catch (err) {
                if (requestId !== this.quoteRequestCounter) return;
                const localLabor = this.isWarrantyActive
                    ? 0
                    : this.selectedItems.reduce((acc, curr) => acc + Number(curr.labor || 0), 0);
                const cgst = Math.round(localLabor * 0.09 * 100) / 100;
                const sgst = Math.round(localLabor * 0.09 * 100) / 100;
                const grandTotal = Math.round((localLabor + cgst + sgst) * 100) / 100;
                this.applySummaryValues(localLabor, cgst, sgst, grandTotal);
            }
        }
    }

    if (typeof document !== 'undefined') {
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', () => {
                window.fixConnectRateCard = new RateCardExplorerController();
            });
        } else {
            window.fixConnectRateCard = new RateCardExplorerController();
        }
    }
})();
