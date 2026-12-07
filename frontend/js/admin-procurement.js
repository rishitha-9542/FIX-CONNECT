/**
 * FixConnect Admin - Spare Parts Procurement & Wilson-Harris EOQ Controller
 * Connects procurement.html to /api/inventory/procurement/... REST APIs.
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

    const NEXT_STATUS_ACTION = {
        DRAFT: { next: 'ISSUED', label: 'Issue PO', cls: 'btn-outline-primary' },
        ISSUED: { next: 'IN_TRANSIT', label: 'Mark In Transit', cls: 'btn-outline-warning' },
        ACKNOWLEDGED: { next: 'IN_TRANSIT', label: 'Mark In Transit', cls: 'btn-outline-warning' },
        IN_TRANSIT: { next: 'RECEIVED', label: 'Receive', cls: 'btn-outline-success' },
        RECEIVED: { next: 'QC_PASSED', label: 'Pass QC', cls: 'btn-outline-primary' },
        QC_PASSED: { next: 'STOCKED_IN_WAREHOUSE', label: 'Stock In', cls: 'btn-outline-dark' }
    };

    const STATUS_BADGE_CLASS = {
        DRAFT: 'status-issued',
        ISSUED: 'status-issued',
        ACKNOWLEDGED: 'status-acknowledged',
        IN_TRANSIT: 'status-transit',
        RECEIVED: 'status-received',
        QC_PASSED: 'status-passed',
        STOCKED_IN_WAREHOUSE: 'status-stocked'
    };

    class AdminProcurementController {
        constructor() {
            this.apiBase = resolveApiBaseUrl();
            this.init();
        }

        async init() {
            this.bindEvents();
            await Promise.all([
                this.loadSummary(),
                this.loadOrders(),
                this.loadCatalogStock(),
                this.recalculateEOQ()
            ]);
        }

        bindEvents() {
            const toggleBtn = document.getElementById('btnToggleNewPoForm');
            const formCard = document.getElementById('newPoFormCard');
            if (toggleBtn && formCard) {
                toggleBtn.addEventListener('click', () => {
                    formCard.style.display = formCard.style.display === 'none' ? 'block' : 'none';
                });
            }

            const submitPoBtn = document.getElementById('btnSubmitPo');
            if (submitPoBtn) {
                submitPoBtn.addEventListener('click', () => this.handleCreatePo());
            }

            ['txtEoqDemand', 'txtEoqOrderCost', 'txtEoqHolding'].forEach(id => {
                const el = document.getElementById(id);
                if (el) {
                    el.addEventListener('input', () => this.recalculateEOQ());
                }
            });

            document.getElementById('btnReorderLowStockAll')?.addEventListener('click', () => this.reorderLowStock());
        }

        showAlert(message, type = 'success') {
            const box = document.getElementById('procureFeedbackAlert');
            if (!box) return;
            box.className = `alert alert-${type} mb-3`;
            box.textContent = message;
            box.style.display = 'block';
        }

        async loadSummary() {
            try {
                const resp = await fetch(`${this.apiBase}/inventory/procurement/summary`, {
                    headers: authHeaders(),
                    credentials: 'include'
                });
                const payload = await resp.json();
                if (!resp.ok || !payload.data) throw new Error(payload.message || `HTTP ${resp.status}`);

                const d = payload.data;
                const elOrders = document.getElementById('kpiActiveOrdersCount');
                const elCommitted = document.getElementById('kpiCommittedValue');
                const elLowStock = document.getElementById('kpiLowStockCount');
                const elLead = document.getElementById('kpiAvgLeadTime');
                const elStockVal = document.getElementById('kpiTotalStockValue');
                const elSkus = document.getElementById('kpiCatalogSkus');

                if (elOrders) elOrders.textContent = `${d.active_orders_count} Orders`;
                if (elCommitted) elCommitted.textContent = `₹${Number(d.committed_value_inr || 0).toLocaleString('en-IN')} committed`;
                if (elLowStock) elLowStock.textContent = `${d.low_stock_skus_count} SKUs`;
                if (elLead) elLead.textContent = `${d.average_lead_time_days} Days`;
                if (elStockVal) elStockVal.textContent = `₹${Number(d.total_stock_value_inr || 0).toLocaleString('en-IN')}`;
                if (elSkus) elSkus.textContent = `${d.total_catalog_skus} tracked catalog SKUs`;
            } catch (err) {
                this.showAlert(`Failed to load procurement metrics: ${err.message}`, 'warning');
            }
        }

        async loadOrders() {
            const tbody = document.getElementById('poTableBody');
            if (!tbody) return;
            try {
                const resp = await fetch(`${this.apiBase}/inventory/procurement/orders`, {
                    headers: authHeaders(),
                    credentials: 'include'
                });
                const payload = await resp.json();
                if (!resp.ok || !Array.isArray(payload.data)) throw new Error(payload.message || `HTTP ${resp.status}`);

                const orders = payload.data;
                if (!orders.length) {
                    tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted py-4">No Purchase Orders recorded yet. Click "+ Draft Purchase Order" above to issue one.</td></tr>';
                    return;
                }

                tbody.innerHTML = '';
                orders.forEach(po => {
                    const tr = document.createElement('tr');
                    const itemsText = (po.items || [])
                        .map(it => `${it.description || it.sku} (${it.quantity} qty)`)
                        .join(', ');
                    const badgeCls = STATUS_BADGE_CLASS[po.status] || 'status-issued';
                    const actionInfo = NEXT_STATUS_ACTION[po.status];
                    const actionHtml = actionInfo
                        ? `<button class="btn btn-sm ${actionInfo.cls}" data-po="${escapeHtml(po.po_number)}" data-next="${escapeHtml(actionInfo.next)}">${escapeHtml(actionInfo.label)}</button>`
                        : '<span class="text-muted small">Completed</span>';

                    tr.innerHTML = `
                        <td class="fw-bold font-monospace">${escapeHtml(po.po_number)}</td>
                        <td>${escapeHtml(po.distributor_name || po.distributor_id)}</td>
                        <td>${escapeHtml(po.destination_hub)}</td>
                        <td>${escapeHtml(itemsText)}</td>
                        <td class="fw-bold">₹${Number(po.grand_total || 0).toFixed(2)}</td>
                        <td><span class="status-badge ${badgeCls}">${escapeHtml(po.status)}</span></td>
                        <td>${actionHtml}</td>
                    `;

                    const btn = tr.querySelector('button[data-po]');
                    if (btn) {
                        btn.addEventListener('click', () => {
                            this.advanceOrderStatus(btn.getAttribute('data-po'), btn.getAttribute('data-next'));
                        });
                    }
                    tbody.appendChild(tr);
                });
            } catch (err) {
                tbody.innerHTML = `<tr><td colspan="7" class="text-center text-danger py-4">Error loading Purchase Orders: ${escapeHtml(err.message)}</td></tr>`;
            }
        }

        async handleCreatePo() {
            const distId = document.getElementById('selPoDistributor')?.value;
            const hub = document.getElementById('selPoHub')?.value;
            const sku = document.getElementById('txtPoSku')?.value?.trim();
            const desc = document.getElementById('txtPoDesc')?.value?.trim();
            const qty = parseInt(document.getElementById('txtPoQty')?.value || '0', 10);
            const rate = parseFloat(document.getElementById('txtPoRate')?.value || '0');

            try {
                const resp = await fetch(`${this.apiBase}/inventory/procurement/orders`, {
                    method: 'POST',
                    headers: authHeaders(),
                    credentials: 'include',
                    body: JSON.stringify({
                        distributor_id: distId,
                        destination_hub: hub,
                        line_items: [{ sku, description: desc, quantity: qty, unit_rate: rate }]
                    })
                });
                const payload = await resp.json();
                if (!resp.ok) throw new Error(payload.message || `HTTP ${resp.status}`);

                this.showAlert(`Purchase Order ${payload.data.po_number} issued and saved.`, 'success');
                const formCard = document.getElementById('newPoFormCard');
                if (formCard) formCard.style.display = 'none';
                await Promise.all([this.loadOrders(), this.loadSummary()]);
            } catch (err) {
                this.showAlert(`Failed to create PO: ${err.message}`, 'danger');
            }
        }

        async advanceOrderStatus(poNumber, nextStatus) {
            try {
                const resp = await fetch(`${this.apiBase}/inventory/procurement/orders/${encodeURIComponent(poNumber)}/status`, {
                    method: 'POST',
                    headers: authHeaders(),
                    credentials: 'include',
                    body: JSON.stringify({ new_status: nextStatus })
                });
                const payload = await resp.json();
                if (!resp.ok) throw new Error(payload.message || `HTTP ${resp.status}`);

                this.showAlert(`PO ${poNumber} transitioned to ${nextStatus}.`, 'success');
                await Promise.all([this.loadOrders(), this.loadSummary()]);
            } catch (err) {
                this.showAlert(`Failed to update PO status: ${err.message}`, 'danger');
            }
        }

        async recalculateEOQ() {
            const demand = parseFloat(document.getElementById('txtEoqDemand')?.value || '0');
            const orderCost = parseFloat(document.getElementById('txtEoqOrderCost')?.value || '0');
            const holding = parseFloat(document.getElementById('txtEoqHolding')?.value || '0');
            const elRes = document.getElementById('lblEoqResult');
            const elOrders = document.getElementById('lblEoqOrdersPerYear');

            if (demand <= 0 || orderCost <= 0 || holding <= 0) return;

            try {
                const resp = await fetch(`${this.apiBase}/inventory/procurement/eoq`, {
                    method: 'POST',
                    headers: authHeaders(),
                    credentials: 'include',
                    body: JSON.stringify({
                        annual_demand_units: demand,
                        ordering_cost_per_po: orderCost,
                        annual_holding_cost_per_unit: holding
                    })
                });
                const payload = await resp.json();
                if (!resp.ok || !payload.data) throw new Error(payload.message || `HTTP ${resp.status}`);

                if (elRes) elRes.textContent = `${payload.data.eoq_units} Units`;
                if (elOrders) elOrders.textContent = `~${payload.data.orders_per_year} orders / year`;
            } catch (err) {
                const eoq = Math.max(1, Math.round(Math.sqrt((2 * demand * orderCost) / holding)));
                if (elRes) elRes.textContent = `${eoq} Units`;
                if (elOrders) elOrders.textContent = `~${(demand / eoq).toFixed(1)} orders / year`;
            }
        }

        async loadCatalogStock() {
            const tbody = document.getElementById('catalogStockTableBody');
            if (!tbody) return;
            try {
                const resp = await fetch(`${this.apiBase}/inventory/parts`, {
                    headers: authHeaders(),
                    credentials: 'include'
                });
                const payload = await resp.json();
                if (!resp.ok || !Array.isArray(payload.data)) throw new Error(payload.message || `HTTP ${resp.status}`);

                tbody.innerHTML = '';
                payload.data.forEach(part => {
                    const tr = document.createElement('tr');
                    tr.innerHTML = `
                        <td class="font-monospace small"><strong>${escapeHtml(part.part_id)}</strong><br>${escapeHtml(part.sku)}</td>
                        <td>${escapeHtml(part.name)}</td>
                        <td class="fw-bold ${part.low_stock ? 'text-danger' : 'text-success'}">${Number(part.stock_quantity || 0)}</td>
                        <td>${Number(part.reorder_threshold || 10)}</td>
                        <td>₹${Number(part.base_price || 0).toFixed(2)}</td>
                        <td><button class="btn btn-sm btn-outline-primary" data-restock="${escapeHtml(part.part_id)}">+10 Restock</button></td>
                    `;
                    tr.querySelector('button').addEventListener('click', () => this.adjustStock(part.part_id, 10));
                    tbody.appendChild(tr);
                });
            } catch (err) {
                tbody.innerHTML = `<tr><td colspan="6" class="text-center text-danger py-3">Error loading spare parts: ${escapeHtml(err.message)}</td></tr>`;
            }
        }

        async adjustStock(partId, deltaQty) {
            try {
                const resp = await fetch(`${this.apiBase}/inventory/parts/${encodeURIComponent(partId)}/adjust`, {
                    method: 'POST',
                    headers: authHeaders(),
                    credentials: 'include',
                    body: JSON.stringify({ delta_quantity: deltaQty, reason: 'Admin quick restock' })
                });
                const payload = await resp.json();
                if (!resp.ok) throw new Error(payload.message || `HTTP ${resp.status}`);
                this.showAlert(`Adjusted ${partId} stock by +${deltaQty}.`, 'success');
                await Promise.all([this.loadCatalogStock(), this.loadSummary()]);
            } catch (err) {
                this.showAlert(`Stock adjustment failed: ${err.message}`, 'danger');
            }
        }

        async reorderLowStock() {
            try {
                const resp = await fetch(`${this.apiBase}/inventory/procurement/reorder-po`, {
                    method: 'POST',
                    headers: authHeaders(),
                    credentials: 'include',
                    body: JSON.stringify({ distributor_id: 'DIST_VJA_01', reorder_quantity: 25 })
                });
                const payload = await resp.json();
                if (!resp.ok) throw new Error(payload.message || `HTTP ${resp.status}`);
                this.showAlert(`Issued automated reorder PO ${payload.data.po_number}.`, 'success');
                await Promise.all([this.loadOrders(), this.loadSummary()]);
            } catch (err) {
                this.showAlert(`Auto-reorder skipped: ${err.message}`, 'warning');
            }
        }
    }

    if (typeof document !== 'undefined') {
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', () => {
                window.fixConnectProcurement = new AdminProcurementController();
            });
        } else {
            window.fixConnectProcurement = new AdminProcurementController();
        }
    }
})();
