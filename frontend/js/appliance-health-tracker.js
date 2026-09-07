/**
 * FIXCONNECT - Customer Appliance Health Tracker & Maintenance Logbook (frontend/js/appliance-health-tracker.js)
 * Tracks user home appliances, maintenance cycles, Vijayawada water hardness wear score,
 * and upcoming preventive maintenance reminders.
 */

class ApplianceHealthTrackerController {
    constructor() {
        this.appliances = [];
        this.init();
    }

    init() {
        this.loadSampleAppliances();
        this.renderAppliances();
        this.bindEvents();
    }

    bindEvents() {
        const addBtn = document.getElementById('addApplianceModalBtn');
        if (addBtn) {
            addBtn.addEventListener('click', () => this.showAddModal());
        }
    }

    loadSampleAppliances() {
        this.appliances = [
            {
                id: 'APP-01',
                nickname: 'Kitchen Refrigerator',
                brand: 'Samsung',
                model: 'RT28T3922S8 253L Inverter',
                category: 'Refrigerator',
                purchaseDate: '2023-04-15',
                lastServiceDate: '2026-03-10',
                healthScore: 88,
                recommendedServiceDays: 95,
                serviceOverdue: false,
                waterFilterTdsRequired: false,
                notes: 'Condenser coil cleaned and new PTC relay installed in March 2026.'
            },
            {
                id: 'APP-02',
                nickname: 'Balcony Washing Machine',
                brand: 'LG',
                model: 'FHM1207ZDL 7.0kg Direct Drive',
                category: 'Washing Machine',
                purchaseDate: '2022-08-20',
                lastServiceDate: '2025-11-05',
                healthScore: 68,
                recommendedServiceDays: 15,
                serviceOverdue: false,
                waterFilterTdsRequired: true,
                notes: 'Descaling overdue due to Krishna river water hardness (TDS > 700 ppm). Limescale build-up likely on heater.'
            },
            {
                id: 'APP-03',
                nickname: 'Master Bedroom AC',
                brand: 'Voltas',
                model: '185V Vectra 1.5 Ton 5-Star Inverter',
                category: 'Air Conditioner',
                purchaseDate: '2021-03-12',
                lastServiceDate: '2026-04-02',
                healthScore: 92,
                recommendedServiceDays: 140,
                serviceOverdue: false,
                waterFilterTdsRequired: false,
                notes: 'Pre-summer foam wash completed. Refrigerant pressure optimal at 130 PSI.'
            }
        ];
    }

    renderAppliances() {
        const grid = document.getElementById('applianceHealthGrid');
        if (!grid) return;

        grid.innerHTML = this.appliances.map(app => {
            const healthColor = app.healthScore >= 80 ? 'text-emerald-500' : (app.healthScore >= 60 ? 'text-amber-500' : 'text-rose-500');
            const healthBadgeBg = app.healthScore >= 80 ? 'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-600' : 'bg-amber-50 dark:bg-amber-950/40 text-amber-600';

            return `
                <div class="p-5 bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 shadow-sm flex flex-col justify-between">
                    <div>
                        <div class="flex items-center justify-between mb-3">
                            <span class="text-xs font-bold uppercase tracking-wider text-slate-400 font-mono">${app.category}</span>
                            <span class="px-2.5 py-0.5 rounded-full text-xs font-bold ${healthBadgeBg}">
                                Health: ${app.healthScore}%
                            </span>
                        </div>

                        <h3 class="text-lg font-bold text-slate-900 dark:text-white mb-0.5">${app.nickname}</h3>
                        <p class="text-xs text-slate-500 dark:text-slate-400 mb-4">${app.brand} • ${app.model}</p>

                        <!-- Health Progress Bar -->
                        <div class="w-full bg-slate-100 dark:bg-slate-700 h-2 rounded-full overflow-hidden mb-4">
                            <div class="h-full rounded-full transition-all duration-500 ${app.healthScore >= 80 ? 'bg-emerald-500' : (app.healthScore >= 60 ? 'bg-amber-500' : 'bg-rose-500')}" style="width: ${app.healthScore}%;"></div>
                        </div>

                        <div class="space-y-1.5 text-xs text-slate-600 dark:text-slate-300 bg-slate-50 dark:bg-slate-900/50 p-3.5 rounded-xl border border-slate-100 dark:border-slate-800 mb-4">
                            <div class="flex justify-between">
                                <span class="text-slate-400">Purchased:</span>
                                <span class="font-medium">${new Date(app.purchaseDate).toLocaleDateString()}</span>
                            </div>
                            <div class="flex justify-between">
                                <span class="text-slate-400">Last Serviced:</span>
                                <span class="font-medium">${new Date(app.lastServiceDate).toLocaleDateString()}</span>
                            </div>
                            <div class="flex justify-between">
                                <span class="text-slate-400">Next Service Due:</span>
                                <span class="font-bold ${app.recommendedServiceDays <= 30 ? 'text-amber-600' : 'text-slate-700 dark:text-slate-200'}">
                                    in ${app.recommendedServiceDays} days
                                </span>
                            </div>
                        </div>

                        ${app.waterFilterTdsRequired ? `
                        <div class="p-2.5 bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900/50 rounded-xl text-xs text-amber-800 dark:text-amber-300 mb-4 flex items-start gap-2">
                            <span>💧</span>
                            <span><strong>Krishna River Hard Water Alert:</strong> High TDS requires drum descaling every 90 days to protect heater element.</span>
                        </div>` : ''}
                    </div>

                    <div class="pt-3 border-t border-slate-100 dark:border-slate-800 flex gap-2">
                        <button onclick="window.fcHealthTracker.bookPreventiveCheck('${app.id}')" class="flex-1 py-2.5 px-3 bg-primary-600 hover:bg-primary-700 text-white font-bold text-xs rounded-xl transition shadow-sm">
                            Book ₹199 Preventive Visit
                        </button>
                        <button onclick="window.fcHealthTracker.viewServiceLog('${app.id}')" class="py-2.5 px-3 border border-slate-200 dark:border-slate-700 hover:bg-slate-50 text-slate-600 dark:text-slate-300 font-semibold text-xs rounded-xl transition">
                            Log
                        </button>
                    </div>
                </div>
            `;
        }).join('');
    }

    bookPreventiveCheck(applianceId) {
        const app = this.appliances.find(a => a.id === applianceId);
        if (!app) return;
        sessionStorage.setItem('fc_prefill_category', app.category);
        sessionStorage.setItem('fc_prefill_brand', app.brand);
        sessionStorage.setItem('fc_prefill_symptom', `Periodic Preventive Inspection & Deep Cleaning for ${app.nickname}`);
        window.location.href = '/customer/booking-wizard.html';
    }

    viewServiceLog(applianceId) {
        const app = this.appliances.find(a => a.id === applianceId);
        if (app) {
            alert(`Service Log for ${app.nickname}:\n\n${app.notes}\n\nLast Inspected by FixConnect verified technician on ${app.lastServiceDate}.`);
        }
    }
}

document.addEventListener('DOMContentLoaded', () => {
    window.fcHealthTracker = new ApplianceHealthTrackerController();
});
