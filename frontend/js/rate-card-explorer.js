/**
 * FixConnect - Transparent Labor Rate Card & Quotation Calculator
 * Displays standardized statutory SAC 998717 labor rates for Vijayawada,
 * calculates 18% GST (9% CGST + 9% SGST), and enforces the 30-Day Free Revisit Guarantee.
 */

(function () {
    'use strict';

    const RATE_CARD_DATA = {
        "AIR_CONDITIONER": [
            { code: "AC_ROUTINE_WASH", name: "Routine Foam Wash & Coil Clean", labor: 499, time: "45 mins", desc: "Foam jet wash indoor unit, filter sanitization, outdoor blow" },
            { code: "AC_JET_DEEP_CLEAN", name: "High-Pressure Jet Pump Deep Clean", labor: 899, time: "75 mins", desc: "Full disassembly jet cleaning, anti-fungal treatment" },
            { code: "AC_COPPER_FLARE", name: "Copper Piping Flare Nut Joint Fix", labor: 350, time: "30 mins", desc: "Flaring joint preparation, brass nut replacement, leak seal" },
            { code: "AC_NITROGEN_TEST", name: "Nitrogen Pressure Leak Detection", labor: 650, time: "60 mins", desc: "High pressure holding test up to 350 PSI across copper coils" },
            { code: "AC_GAS_BRAZING", name: "Silver Alloy Copper Tube Brazing", labor: 750, time: "60 mins", desc: "Oxy-acetylene torch brazing with silver alloy filler rod" },
            { code: "AC_GAS_REFILL", name: "Full Refrigerant Recharge (R32/R410A)", labor: 1200, time: "90 mins", desc: "Vacuum pull to 500 microns, precise electronic scale gas charge" },
            { code: "AC_PCB_REPAIR", name: "Inverter PCB Component Micro-Soldering", labor: 1400, time: "90 mins", desc: "Motherboard IPM / IGBT / optocoupler trace repair" }
        ],
        "REFRIGERATOR": [
            { code: "FRIDGE_THERMOSTAT", name: "Defrost Thermostat / Sensor Swap", labor: 350, time: "30 mins", desc: "Bimetal defrost sensor / mechanical thermostat replacement" },
            { code: "FRIDGE_HEATER", name: "Defrost Heater & Thermal Fuse Service", labor: 450, time: "40 mins", desc: "Quartz glass defrost heating tube replacement" },
            { code: "FRIDGE_RELAY_OLP", name: "PTC Starter Relay & OLP Replacement", labor: 350, time: "30 mins", desc: "Compressor starter relay and overload protector fitment" },
            { code: "FRIDGE_SEALED_SYS", name: "Sealed System Vacuum & Capillary Flush", labor: 1100, time: "90 mins", desc: "Capillary tube chemical flush, copper filter drier change" },
            { code: "FRIDGE_COMPRESSOR", name: "Compressor Replacement & Line Brazing", labor: 1600, time: "120 mins", desc: "De-brazing old unit, mounting new compressor, vacuuming" }
        ],
        "WASHING_MACHINE": [
            { code: "WM_DRAIN_PUMP", name: "Drain Pump Clear & Impeller Service", labor: 399, time: "35 mins", desc: "Drain filter cleanout, foreign object extraction or pump swap" },
            { code: "WM_INLET_VALVE", name: "Water Inlet Solenoid Valve Repair", labor: 350, time: "30 mins", desc: "Solenoid coil testing and diaphragm replacement" },
            { code: "WM_BEARING_OVERHAUL", name: "Drum Bearing & Oil Seal Overhaul", labor: 1500, time: "150 mins", desc: "Tub disassembly, spider arm inspect, dual bearing press" },
            { code: "WM_SUSPENSION_RODS", name: "Anti-Vibration Damper Rod Replacement", labor: 550, time: "45 mins", desc: "Top load suspension hydraulic rod replacement (set of 4)" }
        ],
        "RO_PURIFIER": [
            { code: "RO_FILTER_CHANGE", name: "Multi-Stage Pre-Filter Cartridge Swap", labor: 250, time: "25 mins", desc: "Sediment, activated carbon, and post-carbon filter replacement" },
            { code: "RO_MEMBRANE_FIT", name: "RO Membrane Replacement & Housing De-scale", labor: 350, time: "30 mins", desc: "Membrane housing cleaning, 75/100 GPD membrane fit" },
            { code: "RO_BOOSTER_PUMP", name: "Booster Pump Diaphragm & Head Repair", labor: 450, time: "40 mins", desc: "Booster pump pressure restoration or motor replacement" }
        ],
        "MICROWAVE": [
            { code: "MW_MAGNETRON", name: "Magnetron Vacuum Tube Replacement", labor: 600, time: "45 mins", desc: "High-voltage magnetron replacement and wave-guide cover fit" },
            { code: "MW_HV_CAPACITOR", name: "High Voltage Diode & Capacitor Repair", labor: 450, time: "35 mins", desc: "HV capacitor safe discharge, diode swap, transformer test" }
        ],
        "TELEVISION": [
            { code: "TV_LED_BACKLIGHT", name: "LED Array Backlight Strip Replacement", labor: 1200, time: "90 mins", desc: "Diffuser lift, individual LED array testing and strip replacement" },
            { code: "TV_MOTHERBOARD", name: "Smart TV Mainboard Power Rail Repair", labor: 1100, time: "75 mins", desc: "EEPROM firmware re-flash, buck converter regulator replacement" }
        ]
    };

    class RateCardExplorerController {
        constructor() {
            this.currentCategory = 'AIR_CONDITIONER';
            this.selectedItems = [];
            this.isWarrantyActive = false;
            this.init();
        }

        init() {
            this.bindEvents();
            this.renderServicesList();
            this.updateQuotationSummary();
        }

        bindEvents() {
            // Category tab clicks
            const tabs = document.querySelectorAll('.rate-tab-btn');
            tabs.forEach(tab => {
                tab.addEventListener('click', (e) => {
                    tabs.forEach(t => t.classList.remove('active'));
                    e.currentTarget.classList.add('active');
                    this.currentCategory = e.currentTarget.getAttribute('data-category');
                    this.renderServicesList();
                });
            });

            // Search filter
            const searchInput = document.getElementById('rateCardSearch');
            if (searchInput) {
                searchInput.addEventListener('input', (e) => {
                    this.filterServices(e.target.value);
                });
            }

            // 30-Day Warranty Toggle
            const warrantyCheck = document.getElementById('chkRateCardWarranty');
            if (warrantyCheck) {
                warrantyCheck.addEventListener('change', (e) => {
                    this.isWarrantyActive = e.target.checked;
                    this.updateQuotationSummary();
                });
            }

            // Print quotation button
            const printBtn = document.getElementById('btnPrintQuotation');
            if (printBtn) {
                printBtn.addEventListener('click', () => window.print());
            }
        }

        renderServicesList() {
            const container = document.getElementById('rateCardItemsContainer');
            if (!container) return;

            const items = RATE_CARD_DATA[this.currentCategory] || [];
            container.innerHTML = '';

            items.forEach(item => {
                const card = document.createElement('div');
                card.className = 'rate-card-row';
                card.style.cssText = 'display:flex; justify-content:space-between; align-items:center; padding:12px 16px; border-bottom:1px solid #e2e8f0;';

                const isSelected = this.selectedItems.some(i => i.code === item.code);

                card.innerHTML = `
                    <div style="flex:1;">
                        <div style="display:flex; align-items:center; gap:8px;">
                            <span style="font-weight:600; color:#0f172a;">${item.name}</span>
                            <span style="font-size:0.75rem; background:#f1f5f9; color:#64748b; padding:2px 6px; border-radius:4px;">⏱️ ${item.time}</span>
                        </div>
                        <div style="font-size:0.85rem; color:#64748b; margin-top:2px;">${item.desc}</div>
                    </div>
                    <div style="display:flex; align-items:center; gap:16px;">
                        <div style="font-weight:700; color:#2563eb; font-size:1.1rem;">₹${item.labor}</div>
                        <button class="btn btn-sm ${isSelected ? 'btn-danger' : 'btn-outline-primary'}" data-code="${item.code}">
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
        }

        filterServices(term) {
            const clean = term.toLowerCase().trim();
            const rows = document.querySelectorAll('.rate-card-row');
            rows.forEach(row => {
                const text = row.textContent.toLowerCase();
                row.style.display = text.includes(clean) ? 'flex' : 'none';
            });
        }

        toggleItemSelection(item) {
            const idx = this.selectedItems.findIndex(i => i.code === item.code);
            if (idx >= 0) {
                this.selectedItems.splice(idx, 1);
            } else {
                this.selectedItems.push(item);
            }
            this.renderServicesList();
            this.updateQuotationSummary();
        }

        updateQuotationSummary() {
            let laborTotal = this.selectedItems.reduce((acc, curr) => acc + curr.labor, 0);
            
            // If under 30-Day FixConnect Guarantee, labor is ₹0!
            if (this.isWarrantyActive) {
                laborTotal = 0;
            }

            const cgst = Math.round(laborTotal * 0.09 * 100) / 100;
            const sgst = Math.round(laborTotal * 0.09 * 100) / 100;
            const grandTotal = Math.round((laborTotal + cgst + sgst) * 100) / 100;

            const elLabor = document.getElementById('quoteLaborTotal');
            const elCgst = document.getElementById('quoteCgst');
            const elSgst = document.getElementById('quoteSgst');
            const elGrand = document.getElementById('quoteGrandTotal');
            const elWarrantyBadge = document.getElementById('quoteWarrantyBadge');

            if (elLabor) elLabor.textContent = `₹${laborTotal.toFixed(2)}`;
            if (elCgst) elCgst.textContent = `₹${cgst.toFixed(2)}`;
            if (elSgst) elSgst.textContent = `₹${sgst.toFixed(2)}`;
            if (elGrand) elGrand.textContent = `₹${grandTotal.toFixed(2)}`;

            if (elWarrantyBadge) {
                elWarrantyBadge.style.display = this.isWarrantyActive ? 'block' : 'none';
            }
        }
    }

    // Initialize when DOM ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => {
            window.fixConnectRateCard = new RateCardExplorerController();
        });
    } else {
        window.fixConnectRateCard = new RateCardExplorerController();
    }
})();
