/**
 * FixConnect - Multi-Warehouse Stock Transfer & Inter-Depot Rebalancing Controller
 * Connects stock-transfer.html to /api/inventory/transfers endpoints for persistent
 * Auto Nagar, Governorpet, and One Town warehouse transfer manifests & reconciliation.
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

    class StockTransferController {
        constructor() {
            this.apiBase = resolveApiBaseUrl();
            this.transferItems = [];
            this.init();
        }

        init() {
            this.bindAddPart();
            this.bindCreateManifest();
            this.loadManifestsLedger();
        }

        showBanner(html, type = 'success') {
            const alertBox = document.getElementById('manifestCreatedAlert');
            if (!alertBox) return;
            alertBox.style.display = 'block';
            alertBox.className = `alert alert-${type} mb-4`;
            alertBox.innerHTML = html;
        }

        bindAddPart() {
            const btnAdd = document.getElementById('btnAddTransferItem');
            const selectPart = document.getElementById('selTransferPart');
            const txtQty = document.getElementById('txtTransferQty');

            if (btnAdd && selectPart && txtQty) {
                btnAdd.addEventListener('click', () => {
                    const sku = selectPart.value;
                    const name = selectPart.options[selectPart.selectedIndex].text;
                    const qty = parseInt(txtQty.value, 10) || 1;

                    if (qty <= 0) return;

                    this.transferItems.push({ sku, name, quantity: qty, unit_value_inr: 450.0 });
                    this.renderItemsTable();
                    txtQty.value = '1';
                });
            }
        }

        renderItemsTable() {
            const tbody = document.getElementById('transferItemsTableBody');
            if (!tbody) return;

            if (!this.transferItems.length) {
                tbody.innerHTML = '<tr><td colspan="4" class="text-center text-muted py-3">No items added to this manifest yet. Select above and click Add.</td></tr>';
                return;
            }

            tbody.innerHTML = '';
            this.transferItems.forEach((item, index) => {
                const tr = document.createElement('tr');
                tr.innerHTML = `
                    <td class="fw-bold">${escapeHtml(item.sku)}</td>
                    <td>${escapeHtml(item.name)}</td>
                    <td class="fw-bold text-primary">${Number(item.quantity)} Units</td>
                    <td><button class="btn btn-sm btn-outline-danger" data-index="${index}">✕</button></td>
                `;
                tr.querySelector('button').addEventListener('click', () => {
                    this.transferItems.splice(index, 1);
                    this.renderItemsTable();
                });
                tbody.appendChild(tr);
            });
        }

        bindCreateManifest() {
            const btnSubmit = document.getElementById('btnSubmitTransferManifest');
            if (!btnSubmit) return;

            btnSubmit.addEventListener('click', async () => {
                if (this.transferItems.length === 0) {
                    this.showBanner('Please add at least one spare part to the transfer manifest.', 'warning');
                    return;
                }

                const src = document.getElementById('selSourceWarehouse').value;
                const tgt = document.getElementById('selTargetWarehouse').value;

                if (src === tgt) {
                    this.showBanner('Source and destination warehouses cannot be the same.', 'danger');
                    return;
                }

                try {
                    const resp = await fetch(`${this.apiBase}/inventory/transfers`, {
                        method: 'POST',
                        headers: authHeaders(),
                        credentials: 'include',
                        body: JSON.stringify({
                            source_wh_id: src,
                            target_wh_id: tgt,
                            items: this.transferItems,
                            auto_dispatch: true
                        })
                    });
                    const payload = await resp.json();
                    if (!resp.ok || !payload.data) {
                        throw new Error(payload.message || `HTTP ${resp.status}`);
                    }
                    const m = payload.data;
                    this.showBanner(
                        `<strong>✓ Manifest Dispatched: ${escapeHtml(m.manifest_id)}</strong><br>` +
                        `In transit from <strong>${escapeHtml(m.source_warehouse)}</strong> to <strong>${escapeHtml(m.target_warehouse)}</strong> (${Number(m.total_quantity)} units).`,
                        'success'
                    );
                    this.transferItems = [];
                    this.renderItemsTable();
                    await this.loadManifestsLedger();
                } catch (err) {
                    this.showBanner(`Failed to dispatch transfer manifest: ${escapeHtml(err.message)}`, 'danger');
                }
            });
        }

        async loadManifestsLedger() {
            const tbody = document.getElementById('transferManifestsLedgerBody');
            if (!tbody) return;
            try {
                const resp = await fetch(`${this.apiBase}/inventory/transfers`, {
                    headers: authHeaders(),
                    credentials: 'include'
                });
                const payload = await resp.json();
                if (!resp.ok || !Array.isArray(payload.data)) {
                    throw new Error(payload.message || `HTTP ${resp.status}`);
                }

                const list = payload.data;
                if (!list.length) {
                    tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted py-3">No stock transfer manifests recorded yet.</td></tr>';
                    return;
                }

                tbody.innerHTML = '';
                list.forEach(m => {
                    const tr = document.createElement('tr');
                    let actionHtml = '<span class="text-muted small">Reconciled</span>';
                    if (m.status === 'REQUESTED') {
                        actionHtml = `<button class="btn btn-sm btn-outline-primary" data-action="dispatch" data-id="${escapeHtml(m.manifest_id)}">Dispatch</button>`;
                    } else if (m.status === 'IN_TRANSIT') {
                        actionHtml = `<button class="btn btn-sm btn-outline-success" data-action="receive" data-id="${escapeHtml(m.manifest_id)}">Receive &amp; Reconcile</button>`;
                    }

                    tr.innerHTML = `
                        <td class="fw-bold font-monospace">${escapeHtml(m.manifest_id)}</td>
                        <td>${escapeHtml(m.source_warehouse)} &rarr; ${escapeHtml(m.target_warehouse)}</td>
                        <td>${Number(m.total_quantity || 0)} Units</td>
                        <td><span class="badge bg-light text-dark border">${escapeHtml(m.status)}</span></td>
                        <td>${actionHtml}</td>
                    `;

                    const btn = tr.querySelector('button[data-id]');
                    if (btn) {
                        btn.addEventListener('click', () => {
                            const id = btn.getAttribute('data-id');
                            const act = btn.getAttribute('data-action');
                            if (act === 'dispatch') {
                                this.dispatchExistingManifest(id);
                            } else {
                                this.receiveManifest(id, m.items || []);
                            }
                        });
                    }
                    tbody.appendChild(tr);
                });
            } catch (err) {
                tbody.innerHTML = `<tr><td colspan="5" class="text-center text-danger py-3">Unable to load manifests: ${escapeHtml(err.message)}</td></tr>`;
            }
        }

        async dispatchExistingManifest(manifestId) {
            try {
                const resp = await fetch(`${this.apiBase}/inventory/transfers/${encodeURIComponent(manifestId)}/dispatch`, {
                    method: 'POST',
                    headers: authHeaders(),
                    credentials: 'include'
                });
                const payload = await resp.json();
                if (!resp.ok) throw new Error(payload.message || `HTTP ${resp.status}`);
                this.showBanner(`Manifest <strong>${escapeHtml(manifestId)}</strong> marked IN_TRANSIT.`, 'info');
                await this.loadManifestsLedger();
            } catch (err) {
                this.showBanner(`Dispatch error: ${escapeHtml(err.message)}`, 'danger');
            }
        }

        async receiveManifest(manifestId, items) {
            try {
                const resp = await fetch(`${this.apiBase}/inventory/transfers/${encodeURIComponent(manifestId)}/receive`, {
                    method: 'POST',
                    headers: authHeaders(),
                    credentials: 'include',
                    body: JSON.stringify({ received_items: items, damaged_or_lost_items: [] })
                });
                const payload = await resp.json();
                if (!resp.ok) throw new Error(payload.message || `HTTP ${resp.status}`);
                this.showBanner(`Manifest <strong>${escapeHtml(manifestId)}</strong> received &amp; reconciled.`, 'success');
                await this.loadManifestsLedger();
            } catch (err) {
                this.showBanner(`Reconciliation error: ${escapeHtml(err.message)}`, 'danger');
            }
        }
    }

    if (typeof document !== 'undefined') {
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', () => {
                window.fixConnectStockTransfer = new StockTransferController();
            });
        } else {
            window.fixConnectStockTransfer = new StockTransferController();
        }
    }
})();
