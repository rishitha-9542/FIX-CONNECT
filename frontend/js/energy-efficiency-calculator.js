/**
 * FixConnect - Appliance Energy Audit & ISEER Electricity Savings Controller
 * Calculates APCPDCL electricity bill savings from routine coil foam washing,
 * refrigerant optimization, and capacitor tuning for Andhra Pradesh consumers.
 */

(function () {
    'use strict';

    class EnergyEfficiencyCalculatorController {
        constructor() {
            this.init();
        }

        init() {
            this.bindInputs();
            this.recalculateSavings();
        }

        bindInputs() {
            const inputs = ['selAcTonnage', 'rngDailyHours', 'selDirtSeverity', 'rngGasLoss'];
            inputs.forEach(id => {
                const el = document.getElementById(id);
                if (el) {
                    el.addEventListener('input', () => this.recalculateSavings());
                }
            });
        }

        recalculateSavings() {
            const tonnage = parseFloat(document.getElementById('selAcTonnage')?.value) || 1.5;
            const hours = parseFloat(document.getElementById('rngDailyHours')?.value) || 8.0;
            const dirt = document.getElementById('selDirtSeverity')?.value || 'MODERATE';
            const gasLoss = parseFloat(document.getElementById('rngGasLoss')?.value) || 15.0;

            const lblHours = document.getElementById('lblHoursDisplay');
            if (lblHours) lblHours.textContent = `${hours} Hours / Day`;

            const lblGas = document.getElementById('lblGasLossDisplay');
            if (lblGas) lblGas.textContent = `${gasLoss}% Gas Shortage`;

            // Nominal power: 1.0 Ton ~ 1.0 kW, 1.5 Ton ~ 1.45 kW, 2.0 Ton ~ 1.95 kW
            const nominalKw = tonnage === 1.0 ? 1.0 : (tonnage === 1.5 ? 1.45 : 1.95);

            let dirtPenalty = 0.15;
            if (dirt === 'CLEAN') dirtPenalty = 0.0;
            else if (dirt === 'LIGHT') dirtPenalty = 0.08;
            else if (dirt === 'SEVERE') dirtPenalty = 0.35;

            const gasPenalty = (gasLoss / 100.0) * 0.5;
            const totalInefficiency = dirtPenalty + gasPenalty;

            const operatingKw = nominalKw * (1.0 + totalInefficiency);
            const monthlyHours = hours * 30.0;

            const nominalKwh = nominalKw * monthlyHours;
            const actualKwh = operatingKw * monthlyHours;
            const wastedKwh = actualKwh - nominalKwh;

            // APCPDCL Tiered Bill Calculation
            const currentBill = this.calcApcpdclBill(actualKwh);
            const optimalBill = this.calcApcpdclBill(nominalKwh);
            const monthlySavings = Math.max(0, currentBill - optimalBill);
            const annualSavings = monthlySavings * 12;

            // Render outputs
            const elCurrentBill = document.getElementById('lblCurrentEnergyBill');
            const elOptimalBill = document.getElementById('lblOptimalEnergyBill');
            const elMonthlySavings = document.getElementById('lblMonthlySavingsInr');
            const elAnnualSavings = document.getElementById('lblAnnualSavingsInr');
            const elWastedKwh = document.getElementById('lblWastedUnits');

            if (elCurrentBill) elCurrentBill.textContent = `₹${currentBill.toFixed(2)}`;
            if (elOptimalBill) elOptimalBill.textContent = `₹${optimalBill.toFixed(2)}`;
            if (elMonthlySavings) elMonthlySavings.textContent = `₹${monthlySavings.toFixed(2)}`;
            if (elAnnualSavings) elAnnualSavings.textContent = `₹${annualSavings.toFixed(2)}`;
            if (elWastedKwh) elWastedKwh.textContent = `${wastedKwh.toFixed(1)} Units / Month`;
        }

        calcApcpdclBill(kwh) {
            let cost = 0;
            let rem = kwh;
            if (rem <= 100) {
                cost += rem * 3.85;
            } else if (rem <= 200) {
                cost += (100 * 3.85) + ((rem - 100) * 5.50);
            } else {
                cost += (100 * 3.85) + (100 * 5.50) + ((rem - 200) * 7.80);
            }
            return Math.round(cost * 1.06 * 100) / 100;
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => {
            window.fixConnectEnergy = new EnergyEfficiencyCalculatorController();
        });
    } else {
        window.fixConnectEnergy = new EnergyEfficiencyCalculatorController();
    }
})();
