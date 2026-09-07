/**
 * FIXCONNECT - Interactive Appliance Diagnostic Wizard (frontend/js/diagnostic-wizard.js)
 * Step-by-step diagnostic questionnaire, component isolation, and live estimate calculator.
 * Strictly 100% offline client-side execution with FixConnectApi integration.
 */

class DiagnosticWizardController {
    constructor() {
        this.currentCategory = 'Washing Machine';
        this.currentStep = 0;
        this.answers = {};
        this.diagnosticPath = [];
        this.estimatedCost = { labor: 0, parts: 0, total: 0 };
        this.selectedBrand = 'Samsung';
        this.detectedFault = null;
        this.init();
    }

    init() {
        this.bindEvents();
        this.renderStep();
    }

    bindEvents() {
        const categorySelect = document.getElementById('diagCategorySelect');
        if (categorySelect) {
            categorySelect.addEventListener('change', (e) => {
                this.currentCategory = e.target.value;
                this.resetSession();
            });
        }

        const brandSelect = document.getElementById('diagBrandSelect');
        if (brandSelect) {
            brandSelect.addEventListener('change', (e) => {
                this.selectedBrand = e.target.value;
            });
        }

        const restartBtn = document.getElementById('diagRestartBtn');
        if (restartBtn) {
            restartBtn.addEventListener('click', () => this.resetSession());
        }

        const bookVisitBtn = document.getElementById('diagBookVisitBtn');
        if (bookVisitBtn) {
            bookVisitBtn.addEventListener('click', () => this.proceedToBooking());
        }
    }

    resetSession() {
        this.currentStep = 0;
        this.answers = {};
        this.diagnosticPath = [];
        this.detectedFault = null;
        this.renderStep();
    }

    getTreeForCategory() {
        const trees = {
            'Washing Machine': [
                {
                    id: 'WM_POWER',
                    question: 'Does the washing machine power ON when plugged in and switched on?',
                    questionTe: 'వాషింగ్ మెషిన్ పవర్ ఆన్ అవుతోందా? డిస్ప్లే లైట్లు వెలుగుతున్నాయా?',
                    questionHi: 'क्या वाशिंग मशीन चालू हो रही है? क्या डिस्प्ले लाइटें जल रही हैं?',
                    component: 'Power Cord & Noise Filter Module',
                    yesNext: 'WM_DRAIN_OK',
                    noNext: 'WM_CORD_DEAD',
                    hint: 'Verify wall outlet 230V with another small appliance or lamp first.'
                },
                {
                    id: 'WM_CORD_DEAD',
                    isLeaf: true,
                    title: 'Main Power Supply / Fuse Failure',
                    titleTe: 'మెయిన్ పవర్ సప్లై లేదా ఫ్యూజ్ వైఫల్యం',
                    titleHi: 'मुख्य बिजली आपूर्ति / फ्यूज विफलता',
                    subsystem: 'SMPS Power Controller PCB',
                    estimatedLabor: 450,
                    estimatedParts: 650,
                    procedure: 'Technician will inspect mains power cord, surge protector varistor, and SMPS power transformer.',
                    safetyAlert: 'DO NOT touch frayed wires. High risk of electrical shock.'
                },
                {
                    id: 'WM_DRAIN_OK',
                    question: 'Is wastewater draining out of the machine during the rinse or drain stage?',
                    questionTe: 'మురుగు నీరు వాషింగ్ మెషిన్ నుండి బయటకు పోతోందా?',
                    questionHi: 'क्या वाशिंग मशीन से गंदा पानी बाहर निकल रहा है?',
                    component: 'Drain Pump & Coin Trap',
                    yesNext: 'WM_SPIN_OK',
                    noNext: 'WM_DRAIN_CLOGGED',
                    hint: 'Check if drum remains full of water at the end of the wash cycle.'
                },
                {
                    id: 'WM_DRAIN_CLOGGED',
                    isLeaf: true,
                    title: 'Drain Pump Blockage or Burnt Motor',
                    titleTe: 'డ్రైన్ పంప్ జామ్ లేదా మోటారు కాలిపోవడం',
                    titleHi: 'ड्रेन पंप जाम या मोटर जलना',
                    subsystem: 'Synchronous Drain Pump 30W',
                    estimatedLabor: 350,
                    estimatedParts: 850,
                    procedure: 'Unscrew lower coin trap filter to clear coins/pins; bench test 180 Ohm pump stator coil.',
                    safetyAlert: 'Water may be hot if 60C wash was used. Allow cooling before unscrewing coin trap.'
                },
                {
                    id: 'WM_SPIN_OK',
                    question: 'Does the drum spin at high speed (800+ RPM) without loud banging or heavy vibration?',
                    questionTe: 'డ్రమ్ అధిక వేగంతో సౌండ్ రాకుండా తిరుగుతోందా?',
                    questionHi: 'क्या ड्रम बिना तेज आवाज के तेजी से घूम रहा है?',
                    component: 'Suspension Struts & Bearings',
                    yesNext: 'WM_ALL_GOOD',
                    noNext: 'WM_SUSPENSION_FAIL',
                    hint: 'Notice if the machine physically walks or violently rocks on tiled floors.'
                },
                {
                    id: 'WM_SUSPENSION_FAIL',
                    isLeaf: true,
                    title: 'Tub Shock Absorbers / Spider Arm Wear',
                    titleTe: 'షాక్ అబ్సార్బర్లు లేదా స్పైడర్ ఆర్మ్ అరిగిపోవడం',
                    titleHi: 'शॉक एब्जॉर्बर या स्पाइडर आर्म घिसाव',
                    subsystem: '100N Friction Dampers & Spider Bracket',
                    estimatedLabor: 550,
                    estimatedParts: 1200,
                    procedure: 'Replace pair of lower friction struts; test radial basket deflection for spider crack.',
                    safetyAlert: 'Continuing to spin with broken spider arm can crack outer tub and cause flooding.'
                },
                {
                    id: 'WM_ALL_GOOD',
                    isLeaf: true,
                    title: 'Normal Operating Condition - Routine Maintenance Recommended',
                    titleTe: 'సాధారణ స్థితి - సాధారణ నిర్వహణ సరిపోతుంది',
                    titleHi: 'सामान्य स्थिति - नियमित रखरखाव की आवश्यकता',
                    subsystem: 'General Machine Health',
                    estimatedLabor: 199,
                    estimatedParts: 0,
                    procedure: 'Machine is functional. Recommend 90-day descaling cycle to remove Vijayawada hard water scaling.',
                    safetyAlert: 'Zero immediate safety hazards detected.'
                }
            ],
            'Refrigerator': [
                {
                    id: 'RF_COMP_RUN',
                    question: 'Is the refrigerator compressor vibrating and warm to touch at the lower rear back?',
                    questionTe: 'ఫ్రిజ్ వెనుక భాగంలోని కంప్రెసర్ మోటార్ తిరుగుతోందా? వెచ్చగా ఉందా?',
                    questionHi: 'क्या फ्रिज के पीछे का कंप्रेसर चल रहा है और हल्का गर्म है?',
                    component: 'Hermetic Compressor Motor',
                    yesNext: 'RF_FROST_CHECK',
                    noNext: 'RF_START_RELAY_DEAD',
                    hint: 'Place hand gently on lower black dome at the back; feel for gentle continuous vibration.'
                },
                {
                    id: 'RF_START_RELAY_DEAD',
                    isLeaf: true,
                    title: 'PTC Starter Relay or Overload Protector (OLP) Failure',
                    titleTe: 'పిటిసి స్టార్టర్ రిలే లేదా ఓవర్లోడ్ ప్రొటెక్టర్ వైఫల్యం',
                    titleHi: 'पीटीसी स्टार्टर रिले या ओवरलोड प्रोटेक्टर विफलता',
                    subsystem: 'PTC Solid State Starter Relay',
                    estimatedLabor: 300,
                    estimatedParts: 450,
                    procedure: 'Replace ceramic PTC relay (15-30 Ohm) and bimetal thermal OLP switch.',
                    safetyAlert: 'Disconnect 230V plug before touching compressor electrical junction box.'
                },
                {
                    id: 'RF_FROST_CHECK',
                    question: 'Is there heavy, thick ice buildup on the rear freezer panel blocking air circulation?',
                    questionTe: 'డీప్ ఫ్రీజర్ వెనుక గోడపై దట్టమైన మంచు పేరుకుపోయి గాలి రాకుండా ఆగిపోయిందా?',
                    questionHi: 'क्या फ्रीजर के पीछे की दीवार पर बहुत मोटी बर्फ जम गई है?',
                    component: 'Auto-Defrost Circuit',
                    yesNext: 'RF_DEFROST_FAIL',
                    noNext: 'RF_COOL_NORMAL',
                    hint: 'In frost-free refrigerators, ice should never accumulate into solid white sheets.'
                },
                {
                    id: 'RF_DEFROST_FAIL',
                    isLeaf: true,
                    title: 'Defrost Heater / Bi-metal Thermostat Breakdown',
                    titleTe: 'డీఫ్రాస్ట్ హీటర్ లేదా బైమెటల్ థర్మోస్టాట్ వైఫల్యం',
                    titleHi: 'डीफ्रॉस्ट हीटर या बायो-मेटल थर्मोस्टेट खराबी',
                    subsystem: 'Quartz Defrost Tube & Bimetal Sensor',
                    estimatedLabor: 400,
                    estimatedParts: 680,
                    procedure: 'Test 320 Ohm glass heater element and thermal safety fuse; steam-thaw choked evaporator coils.',
                    safetyAlert: 'Do not chip ice with sharp knives; puncturing aluminum tubes vents flammable R600a gas.'
                },
                {
                    id: 'RF_COOL_NORMAL',
                    isLeaf: true,
                    title: 'Optimal Cooling Operation',
                    titleTe: 'సరైన శీతలీకరణ స్థితి',
                    titleHi: 'उत्तम कूलिंग स्थिति',
                    subsystem: 'Sealed Refrigeration Loop',
                    estimatedLabor: 199,
                    estimatedParts: 0,
                    procedure: 'Freezer and fresh food sections operating within standard temperature thresholds.',
                    safetyAlert: 'Keep rear condenser coil clean of dust to maintain energy efficiency.'
                }
            ]
        };

        return trees[this.currentCategory] || trees['Washing Machine'];
    }

    renderStep() {
        const container = document.getElementById('diagStepContainer');
        if (!container) return;

        const tree = this.getTreeForCategory();
        const currentTargetId = this.diagnosticPath.length === 0 ? tree[0].id : this.diagnosticPath[this.diagnosticPath.length - 1].nextId;
        const currentNode = tree.find(n => n.id === currentTargetId) || tree[0];

        const lang = localStorage.getItem('fc_locale') || 'en';

        if (currentNode.isLeaf) {
            this.detectedFault = currentNode;
            this.renderLeafSummary(container, currentNode, lang);
        } else {
            this.renderQuestion(container, currentNode, lang);
        }
    }

    renderQuestion(container, node, lang) {
        let questionText = node.question;
        if (lang === 'te' && node.questionTe) questionText = node.questionTe;
        if (lang === 'hi' && node.questionHi) questionText = node.questionHi;

        container.innerHTML = `
            <div class="p-6 bg-white dark:bg-slate-800 rounded-2xl shadow-sm border border-slate-200 dark:border-slate-700">
                <div class="flex items-center justify-between mb-4">
                    <span class="text-xs font-bold uppercase tracking-wider text-primary-600 bg-primary-50 dark:bg-primary-900/30 px-3 py-1 rounded-full">
                        ${node.component}
                    </span>
                    <span class="text-xs text-slate-400">Step ${this.diagnosticPath.length + 1}</span>
                </div>
                <h3 class="text-xl font-bold text-slate-900 dark:text-white mb-3 leading-relaxed">
                    ${questionText}
                </h3>
                <p class="text-sm text-slate-500 dark:text-slate-400 mb-6 italic">
                    💡 ${node.hint || node.testMethodology || ''}
                </p>
                <div class="grid grid-cols-2 gap-4">
                    <button id="diagBtnYes" class="w-full py-4 px-6 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-lg shadow-sm transition flex items-center justify-center gap-2">
                        <span>✓</span> <span>YES</span>
                    </button>
                    <button id="diagBtnNo" class="w-full py-4 px-6 rounded-xl bg-rose-600 hover:bg-rose-700 text-white font-bold text-lg shadow-sm transition flex items-center justify-center gap-2">
                        <span>✗</span> <span>NO</span>
                    </button>
                </div>
            </div>
        `;

        document.getElementById('diagBtnYes').onclick = () => {
            this.diagnosticPath.push({ id: node.id, answer: true, nextId: node.yesNext });
            this.renderStep();
        };

        document.getElementById('diagBtnNo').onclick = () => {
            this.diagnosticPath.push({ id: node.id, answer: false, nextId: node.noNext });
            this.renderStep();
        };
    }

    renderLeafSummary(container, leaf, lang) {
        let titleText = leaf.title;
        if (lang === 'te' && leaf.titleTe) titleText = leaf.titleTe;
        if (lang === 'hi' && leaf.titleHi) titleText = leaf.titleHi;

        const labor = leaf.estimatedLabor || 350;
        const parts = leaf.estimatedParts || 0;
        const total = labor + parts;

        container.innerHTML = `
            <div class="p-6 bg-white dark:bg-slate-800 rounded-2xl shadow-sm border border-slate-200 dark:border-slate-700">
                <div class="flex items-center gap-2 mb-3">
                    <span class="p-2 rounded-lg bg-amber-100 text-amber-700 dark:bg-amber-900/40 dark:text-amber-300 text-xl font-bold">⚠️</span>
                    <div>
                        <span class="text-xs font-bold uppercase tracking-wider text-slate-400">Identified Root Cause</span>
                        <h3 class="text-xl font-extrabold text-slate-900 dark:text-white">${titleText}</h3>
                    </div>
                </div>

                <div class="p-4 bg-slate-50 dark:bg-slate-900/50 rounded-xl my-4 text-sm space-y-2 border border-slate-100 dark:border-slate-800">
                    <div class="flex justify-between">
                        <span class="text-slate-500">Subsystem Affected:</span>
                        <span class="font-semibold text-slate-800 dark:text-slate-200">${leaf.subsystem}</span>
                    </div>
                    <div class="flex justify-between">
                        <span class="text-slate-500">Doorstep Visit Fee:</span>
                        <span class="font-semibold text-emerald-600">₹0 (Free Visit)</span>
                    </div>
                    <div class="flex justify-between">
                        <span class="text-slate-500">Inspection & Diagnostics:</span>
                        <span class="font-semibold text-slate-800 dark:text-slate-200">₹199</span>
                    </div>
                    <div class="flex justify-between">
                        <span class="text-slate-500">Estimated Labor:</span>
                        <span class="font-semibold text-slate-800 dark:text-slate-200">₹${labor}</span>
                    </div>
                    ${parts > 0 ? `
                    <div class="flex justify-between">
                        <span class="text-slate-500">Estimated OEM Parts:</span>
                        <span class="font-semibold text-slate-800 dark:text-slate-200">₹${parts}</span>
                    </div>` : ''}
                    <div class="pt-2 border-t border-slate-200 dark:border-slate-700 flex justify-between text-base font-bold">
                        <span class="text-slate-900 dark:text-white">Estimated Repair Total:</span>
                        <span class="text-primary-600">₹${total}</span>
                    </div>
                </div>

                <div class="p-3 bg-rose-50 dark:bg-rose-950/30 border border-rose-200 dark:border-rose-900 rounded-xl text-xs text-rose-700 dark:text-rose-300 mb-6">
                    <strong>Safety Notice:</strong> ${leaf.safetyAlert}
                </div>

                <div class="flex gap-4">
                    <button id="diagBookVisitBtnAction" class="flex-1 py-4 px-6 rounded-xl bg-primary-600 hover:bg-primary-700 text-white font-bold text-center shadow-sm transition">
                        Book Verified Technician (₹0 Advance)
                    </button>
                    <button id="diagRestartAction" class="py-4 px-5 rounded-xl border border-slate-300 dark:border-slate-600 text-slate-600 dark:text-slate-300 hover:bg-slate-100 font-semibold transition">
                        Restart
                    </button>
                </div>
            </div>
        `;

        document.getElementById('diagBookVisitBtnAction').onclick = () => this.proceedToBooking();
        document.getElementById('diagRestartAction').onclick = () => this.resetSession();
    }

    proceedToBooking() {
        const symptomDesc = this.detectedFault ? `${this.currentCategory}: ${this.detectedFault.title}` : `${this.currentCategory} Diagnostic Request`;
        sessionStorage.setItem('fc_prefill_category', this.currentCategory);
        sessionStorage.setItem('fc_prefill_brand', this.selectedBrand);
        sessionStorage.setItem('fc_prefill_symptom', symptomDesc);
        window.location.href = '/customer/booking-wizard.html';
    }
}

document.addEventListener('DOMContentLoaded', () => {
    window.fcDiagnosticWizard = new DiagnosticWizardController();
});
