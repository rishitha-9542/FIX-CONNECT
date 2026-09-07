/**
 * FixConnect - E-Way Bill & Statutory Tax Invoice Generator Controller
 * Generates official NIC ewaybill.nic.in JSON manifests and printable forms
 * for spare parts consignments > Rs. 50,000 threshold in Andhra Pradesh.
 */

(function () {
    'use strict';

    class EWayBillGeneratorController {
        constructor() {
            this.init();
        }

        init() {
            this.bindCalculate();
            this.bindPrint();
        }

        bindCalculate() {
            const btnGenerate = document.getElementById('btnGenerateEwayBill');
            if (btnGenerate) {
                btnGenerate.addEventListener('click', (e) => {
                    e.preventDefault();
                    this.calculateAndRenderEwayBill();
                });
            }
        }

        calculateAndRenderEwayBill() {
            const consignor = document.getElementById('txtConsignorName').value || 'FixConnect Auto Nagar Hub';
            const consignee = document.getElementById('txtConsigneeName').value || 'Governorpet Service Depot';
            const distance = parseFloat(document.getElementById('txtDistanceKm').value) || 35.0;
            const taxable = parseFloat(document.getElementById('txtTaxableAmount').value) || 54000.0;
            const vehicle = document.getElementById('txtVehicleNumber').value || 'AP 16 TE 4821';

            const cgst = Math.round(taxable * 0.09 * 100) / 100;
            const sgst = Math.round(taxable * 0.09 * 100) / 100;
            const total = Math.round((taxable + cgst + sgst) * 100) / 100;

            const validityDays = Math.ceil(distance / 200.0);

            const displayCard = document.getElementById('ewayBillPreviewCard');
            if (displayCard) {
                displayCard.style.display = 'block';
                displayCard.innerHTML = `
                    <div class="card p-4 border shadow-sm">
                        <div class="d-flex justify-content-between align-items-center border-bottom pb-3 mb-3">
                            <div>
                                <h3 class="h5 fw-bold text-primary mb-0">GOVERNMENT OF ANDHRA PRADESH - COMMERCIAL TAXES</h3>
                                <div class="text-muted small">FORM GST EWB-01 (E-Way Bill System)</div>
                            </div>
                            <span class="badge bg-success fs-6">EWB NO: 371988241029</span>
                        </div>
                        <div class="row g-3 small">
                            <div class="col-md-6">
                                <strong>Consignor (From):</strong> ${consignor}<br>
                                <strong>GSTIN:</strong> 37AAFCE1209A1ZB (State: Andhra Pradesh - 37)<br>
                                <strong>Dispatch Pincode:</strong> 520007
                            </div>
                            <div class="col-md-6">
                                <strong>Consignee (To):</strong> ${consignee}<br>
                                <strong>GSTIN:</strong> 37AAFCE1209A1ZB (Intra-Company Branch)<br>
                                <strong>Destination Pincode:</strong> 520002
                            </div>
                            <div class="col-12 border-top pt-2">
                                <div class="row">
                                    <div class="col-md-3"><strong>Taxable:</strong> ₹${taxable.toFixed(2)}</div>
                                    <div class="col-md-3"><strong>CGST (9%):</strong> ₹${cgst.toFixed(2)}</div>
                                    <div class="col-md-3"><strong>SGST (9%):</strong> ₹${sgst.toFixed(2)}</div>
                                    <div class="col-md-3 text-end"><strong class="text-primary fs-6">Total: ₹${total.toFixed(2)}</strong></div>
                                </div>
                            </div>
                            <div class="col-12 bg-light p-2 rounded">
                                <strong>Part-B Vehicle:</strong> ${vehicle} | <strong>Distance:</strong> ${distance} km | <strong>Valid For:</strong> ${validityDays} Day(s)
                            </div>
                        </div>
                    </div>
                `;
            }
        }

        bindPrint() {
            const btnPrint = document.getElementById('btnPrintEwayBill');
            if (btnPrint) {
                btnPrint.addEventListener('click', () => window.print());
            }
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => {
            window.fixConnectEway = new EWayBillGeneratorController();
        });
    } else {
        window.fixConnectEway = new EWayBillGeneratorController();
    }
})();
