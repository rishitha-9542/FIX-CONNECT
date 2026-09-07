/**
 * FixConnect - Multi-Warehouse Stock Transfer & Inter-Depot Rebalancing Controller
 * Manages movements between Auto Nagar Regional Depot, Governorpet Transit Point,
 * and One Town West Branch.
 */

(function () {
    'use strict';

    class StockTransferController {
        constructor() {
            this.transferItems = [];
            this.init();
        }

        init() {
            this.bindAddPart();
            this.bindCreateManifest();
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

                    this.transferItems.push({ sku, name, qty });
                    this.renderItemsTable();
                    txtQty.value = '1';
                });
            }
        }

        renderItemsTable() {
            const tbody = document.getElementById('transferItemsTableBody');
            if (!tbody) return;

            tbody.innerHTML = '';
            this.transferItems.forEach((item, index) => {
                const tr = document.createElement('tr');
                tr.innerHTML = `
                    <td class="fw-bold">${item.sku}</td>
                    <td>${item.name}</td>
                    <td class="fw-bold text-primary">${item.qty} Units</td>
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
            if (btnSubmit) {
                btnSubmit.addEventListener('click', () => {
                    if (this.transferItems.length === 0) {
                        alert('Please add at least one spare part to the transfer manifest.');
                        return;
                    }

                    const src = document.getElementById('selSourceWarehouse').value;
                    const tgt = document.getElementById('selTargetWarehouse').value;

                    if (src === tgt) {
                        alert('Source and destination warehouses cannot be the same.');
                        return;
                    }

                    const alertBox = document.getElementById('manifestCreatedAlert');
                    if (alertBox) {
                        alertBox.style.display = 'block';
                        alertBox.className = 'alert alert-success';
                        alertBox.innerHTML = `
                            <strong>✓ Manifest Created: TRF-VJA-2026-091</strong><br>
                            Dispatched from <strong>${src}</strong> to <strong>${tgt}</strong>. Driver assigned.
                        `;
                        this.transferItems = [];
                        this.renderItemsTable();
                    }
                });
            }
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => {
            window.fixConnectStockTransfer = new StockTransferController();
        });
    } else {
        window.fixConnectStockTransfer = new StockTransferController();
    }
})();
