/**
 * FIXCONNECT - Client-Side Internationalization (I18n) Engine
 * Provides complete trilingual localization for English (en), Telugu (te), and Hindi (hi).
 * Works 100% offline with zero external translation APIs.
 * Supports data-i18n attributes, dynamic DOM text node translation, and persistent language selection.
 */

// Embedded offline dictionary covering core navigation, metrics, statuses, and appliances
const FC_LOCAL_DICTIONARY = {
  // Common UI & Navigation
  'Home': { te: 'హోమ్', hi: 'होम' },
  'Dashboard': { te: 'డాష్‌బోర్డ్', hi: 'डैशबोर्ड' },
  'Customer Dashboard': { te: 'కస్టమర్ డాష్‌బోర్డ్', hi: 'ग्राहक डैशबोर्ड' },
  'Technician Console': { te: 'టెక్నీషియన్ కన్సోల్', hi: 'तकनीशियन कंसोल' },
  'Operations Console': { te: 'ఆపరేషన్స్ కన్సోల్', hi: 'संचालन कंसोल' },
  'Find Service': { te: 'సర్వీస్ కనుగొనండి', hi: 'सेवा खोजें' },
  'AI Diagnosis': { te: 'ఏఐ డయాగ్నోసిస్', hi: 'एआई निदान' },
  'How It Works': { te: 'ఇది ఎలా పని చేస్తుంది', hi: 'यह कैसे काम करता है' },
  'Pricing & Fees': { te: 'ధరలు & ఛార్జీలు', hi: 'मूल्य निर्धारण और शुल्क' },
  'Contact Support': { te: 'మమ్మల్ని సంప్రదించండి', hi: 'सहायता से संपर्क करें' },
  'My Bookings': { te: 'నా బుకింగ్‌లు', hi: 'मेरी बुकिंग्स' },
  'Recent Bookings': { te: 'ఇటీవలి బుకింగ్‌లు', hi: 'हालिया बुकिंग्स' },
  'Booking Tracking': { te: 'బుకింగ్ ట్రాకింగ్', hi: 'बुकिंग ट्रैकिंग' },
  'Inspections': { te: 'తనిఖీలు', hi: 'निरीक्षण' },
  'Estimates': { te: 'ఎస్టిమేట్‌లు', hi: 'अनुमान' },
  'Payments': { te: 'చెల్లింపులు', hi: 'भुगतान' },
  'Repair History & Warranty': { te: 'రిపేర్ చరిత్ర & వారంటీ', hi: 'मरम्मत इतिहास और वारंटी' },
  'Reviews & Ratings': { te: 'సమీక్షలు & రేటింగ్‌లు', hi: 'समीक्षाएं और रेटिंग' },
  'Complaints / Disputes': { te: 'ఫిర్యాదులు / వివాదాలు', hi: 'शिकायतें / विवाद' },
  'Failure & No-Show Help': { te: 'విఫలమైన సహాయం', hi: 'विफलता और सहायता' },
  'Notifications': { te: 'నోటిఫికేషన్‌లు', hi: 'सूचनाएं' },
  'Profile & Addresses': { te: 'ప్రొఫైల్ & చిరునామాలు', hi: 'प्रोफ़ाइल और पते' },
  'Logout': { te: 'లాగౌట్', hi: 'लॉगआउट' },
  'Sign In': { te: 'సైన్ ఇన్', hi: 'साइन इन' },
  'Create Free Account': { te: 'ఉచిత ఖాతాను సృష్టించండి', hi: 'निःशुल्क खाता बनाएं' },
  'Book New Repair': { te: 'కొత్త రిపేర్ బుక్ చేయండి', hi: 'नई मरम्मत बुक करें' },
  'Book Technician': { te: 'టెక్నీషియన్ను బుక్ చేయండి', hi: 'तकनीशियन बुक करें' },
  'Book for ₹0': { te: '₹0 తో బుక్ చేయండి', hi: '₹0 में बुक करें' },
  'Book Your First Service (₹0 Fee)': { te: 'మీ మొదటి సేవను బుక్ చేయండి (₹0 రుసుము)', hi: 'अपनी पहली सेवा बुक करें (₹0 शुल्क)' },
  'Zero Booking Fee Guarantee': { te: '₹0 బుకింగ్ రుసుము గ్యారెంటీ', hi: '₹0 बुकिंग शुल्क गारंटी' },
  'Fixed Doorstep Inspection Fee: ₹199': { te: 'ఖచ్చితమైన ఇంటి వద్ద తనిఖీ రుసుము: ₹199', hi: 'निश्चित डोरस्टेप निरीक्षण शुल्क: ₹199' },
  '30-Day Post-Service Warranty': { te: '30 రోజుల సేవా హామీ (వారంటీ)', hi: '30-दिन की सेवा वारंटी' },

  // Dashboard Metrics & Headers
  'Active Booking': { te: 'యాక్టివ్ బుకింగ్', hi: 'सक्रिय बुकिंग' },
  'Upcoming Visit': { te: 'రాబోయే సందర్శన', hi: 'आगामी दौरा' },
  'Pending Estimate': { te: 'పెండింగ్ ఎస్టిమేట్', hi: 'लंबित अनुमान' },
  'Completed Repairs': { te: 'పూర్తయిన రిపేర్లు', hi: 'पूर्ण मरम्मत' },
  'Pending Payments': { te: 'పెండింగ్ చెల్లింపులు', hi: 'लंबित भुगतान' },
  'Open Complaints': { te: 'ఓపెన్ ఫిర్యాదులు', hi: 'खुली शिकायतें' },
  'Reliability Metrics': { te: 'విశ్వసనీయత కొలమానాలు', hi: 'विश्वसनीयता मेट्रिक्स' },
  'Reliability Score': { te: 'విశ్వసనీయత స్కోర్', hi: 'विश्वसनीयता स्कोर' },
  'Earnings & Payouts': { te: 'సంపాదన & చెల్లింపులు', hi: 'कमाई और भुगतान' },
  'Completed Jobs': { te: 'పూర్తయిన పనులు', hi: 'पूर्ण कार्य' },
  'Incoming Requests': { te: 'వచ్చిన అభ్యర్థనలు', hi: 'आने वाले अनुरोध' },
  'Need Another Appliance Repaired?': { te: 'మరొక ఉపకరణం రిపేర్ చేయించాలా?', hi: 'क्या किसी अन्य उपकरण की मरम्मत करानी है?' },
  'Latest Updates': { te: 'తాజా సమాచారం', hi: 'नवीनतम अपडेट' },
  'View All': { te: 'అన్నీ చూడండి', hi: 'सभी देखें' },
  'Track': { te: 'ట్రాక్ చేయండి', hi: 'ट्रैक करें' },
  'Track Real-Time': { te: 'రియల్ టైమ్ ట్రాక్ చేయండి', hi: 'रीयल-टाइम ट्रैक करें' },
  'View Timeline': { te: 'టైమ్‌లైన్ చూడండి', hi: 'समयरेखा देखें' },
  'Review & Approve': { te: 'సమీక్షించి ఆమోదించండి', hi: 'समीक्षा करें और स्वीकृत करें' },
  'Booking ID': { te: 'బుకింగ్ ID', hi: 'बुकिंग आईडी' },
  'Device & Issue': { te: 'పరికరం & సమస్య', hi: 'उपकरण और समस्या' },
  'Technician': { te: 'టెక్నీషియన్', hi: 'तकनीशियन' },
  'Scheduled': { te: 'షెడ్యూల్ చేయబడింది', hi: 'निर्धारित' },
  'Status': { te: 'స్థితి', hi: 'स्थिति' },
  'Action': { te: 'చర్య', hi: 'कार्रवाई' },
  'Actions': { te: 'చర్యలు', hi: 'कार्रवाइयां' },
  'Submit': { te: 'సమర్పించండి', hi: 'जमा करें' },
  'Cancel': { te: 'రద్దు చేయండి', hi: 'रद्द करें' },
  'Save Changes': { te: 'మార్పులను సేవ్ చేయండి', hi: 'परिवर्तन सहेजें' },
  'Confirm': { te: 'నిర్ధారించండి', hi: 'पुष्टि करें' },
  'Select Language': { te: 'భాషను ఎంచుకోండి', hi: 'भाषा चुनें' },
  'Coverage: Vijayawada Metro (520010)': { te: 'సేవా పరిధి: విజయవాడ మెట్రో (520010)', hi: 'कवरेज: विजयवाड़ा मेट्रो (520010)' },
  'Vijayawada Control Center': { te: 'విజయవాడ కంట్రోల్ సెంటర్', hi: 'विजयवाड़ा नियंत्रण केंद्र' },
  'Master Network Healthy': { te: 'ప్రధాన నెట్‌వర్క్ క్రియాశీలంగా ఉంది', hi: 'मास्टर नेटवर्क स्वस्थ' },
  'Platform Master Dashboard': { te: 'ప్లాట్‌ఫారమ్ మాస్టర్ డాష్‌బోర్డ్', hi: 'प्लेटफ़ॉर्म मास्टर डैशबोर्ड' },

  // Appliance Categories
  'Washing Machine': { te: 'వాషింగ్ మెషిన్', hi: 'वाशिंग मशीन' },
  'Refrigerator': { te: 'రిఫ్రిజిరేటర్', hi: 'रेफ्रिजरेटर' },
  'Air Conditioner': { te: 'ఎయిర్ కండీషనర్', hi: 'एयर कंडीशनर' },
  'Television': { te: 'టెలివిజన్', hi: 'टेलीविज़न' },
  'Laptop': { te: 'ల్యాప్‌టాప్', hi: 'लैपटॉप' },
  'Microwave Oven': { te: 'మైక్రోవేవ్ ఓవెన్', hi: 'माइक्रोवेव ओवन' },
  'Water Purifier': { te: 'వాటర్ ప్యూరిఫైయర్', hi: 'वाटर प्यूरीफायर' },
  'Chimney & Hob': { te: 'చిమ్నీ & హాబ్', hi: 'चिमनी और हॉब' },

  // Statuses
  'BOOKED': { te: 'బుక్ చేయబడింది', hi: 'बुक किया गया' },
  'ASSIGNED': { te: 'టెక్నీషియన్ కేటాయించబడింది', hi: 'तकनीशियन सौंपा गया' },
  'ACCEPTED': { te: 'ఆమోదించబడింది', hi: 'स्वीकृत' },
  'ON_THE_WAY': { te: 'దారిలో ఉన్నారు', hi: 'रास्ते में' },
  'ARRIVED': { te: 'చేరుకున్నారు', hi: 'पहुंच गए' },
  'INSPECTION_STARTED': { te: 'తనిఖీ ప్రారంభమైంది', hi: 'निरीक्षण शुरू' },
  'INSPECTION_COMPLETED': { te: 'తనిఖీ పూర్తయింది', hi: 'निरीक्षण पूर्ण' },
  'ESTIMATE_PROVIDED': { te: 'ఎస్టిమేట్ సమర్పించబడింది', hi: 'अनुमान प्रदान किया गया' },
  'REPAIR_APPROVED': { te: 'రిపేర్ ఆమోదించబడింది', hi: 'मरम्मत स्वीकृत' },
  'REPAIR_IN_PROGRESS': { te: 'రిపేర్ జరుగుతోంది', hi: 'मरम्मत जारी' },
  'COMPLETED': { te: 'పూర్తయింది', hi: 'पूर्ण' },
  'CANCELLED': { te: 'రద్దు చేయబడింది', hi: 'रद्द' },
  'LIVE ACTION': { te: 'లైవ్ అప్‌డేట్', hi: 'लाइव एक्शन' }
};

class I18nEngine {
  constructor() {
    this.supportedLanguages = {
      'en': { name: 'English', native: 'English', flag: '🇬🇧' },
      'te': { name: 'Telugu', native: 'తెలుగు', flag: '🇮🇳' },
      'hi': { name: 'Hindi', native: 'हिन्दी', flag: '🇮🇳' }
    };
    this.currentLang = this.getInitialLanguage();
    this.translations = {};
    this.localDict = FC_LOCAL_DICTIONARY;
    this.isLoading = false;
    this.init();
  }

  getInitialLanguage() {
    const urlParams = new URLSearchParams(window.location.search);
    const langParam = urlParams.get('lang');
    if (langParam && this.supportedLanguages[langParam]) {
      localStorage.setItem('fixconnect_language', langParam);
      return langParam;
    }
    const saved = localStorage.getItem('fixconnect_language');
    if (saved && this.supportedLanguages[saved]) {
      return saved;
    }
    return 'en';
  }

  async init() {
    await this.loadTranslations(this.currentLang);
    this.renderLanguageSelector();
    this.applyTranslations();
    this.syncWithBackend();
    this.checkFirstScreenLanguagePrompt();
  }

  async loadTranslations(lang) {
    this.isLoading = true;
    try {
      let res = await fetch(`/api/i18n/locales/${lang}`).catch(() => null);
      if (res && res.ok) {
        const data = await res.json();
        this.translations = data.data || data;
      } else {
        // Try relative path to locales/
        const relativePaths = [
          `../locales/${lang}.json`,
          `../../locales/${lang}.json`,
          `locales/${lang}.json`,
          `/frontend/locales/${lang}.json`
        ];
        for (const p of relativePaths) {
          try {
            const fRes = await fetch(p);
            if (fRes.ok) {
              this.translations = await fRes.json();
              break;
            }
          } catch (err) {}
        }
      }
    } catch (e) {
      console.warn(`[I18n] Fallback dictionary active for ${lang}`);
    } finally {
      this.isLoading = false;
    }
  }

  t(keyPath, defaultVal = '') {
    if (!keyPath) return defaultVal;
    // 1. Try loaded translations object
    const keys = keyPath.split('.');
    let current = this.translations;
    for (const k of keys) {
      if (current && typeof current === 'object' && k in current) {
        current = current[k];
      } else {
        current = null;
        break;
      }
    }
    if (typeof current === 'string') return current;

    // 2. Try embedded dictionary
    if (this.currentLang !== 'en' && this.localDict[keyPath]) {
      const match = this.localDict[keyPath][this.currentLang];
      if (match) return match;
    }

    return defaultVal || keyPath;
  }

  translateText(text) {
    if (!text) return text;
    const clean = text.trim();
    if (!clean) return text;

    if (this.currentLang === 'en') {
      return clean;
    }

    // Direct match
    if (this.localDict[clean] && this.localDict[clean][this.currentLang]) {
      return this.localDict[clean][this.currentLang];
    }

    return clean;
  }

  applyTranslations(rootElement = document) {
    const lang = this.currentLang;
    document.documentElement.lang = lang;

    // 1. Elements with explicit data-i18n
    const elements = rootElement.querySelectorAll('[data-i18n]');
    elements.forEach(el => {
      const key = el.getAttribute('data-i18n');
      const translation = this.t(key);
      if (translation && translation !== key) {
        if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
          if (el.type === 'button' || el.type === 'submit') el.value = translation;
        } else {
          el.textContent = translation;
        }
      }
    });

    // 2. Placeholders
    const placeholders = rootElement.querySelectorAll('[data-i18n-placeholder]');
    placeholders.forEach(el => {
      const key = el.getAttribute('data-i18n-placeholder');
      const translation = this.t(key);
      if (translation && translation !== key) el.placeholder = translation;
    });

    // 3. Titles / Tooltips
    const titles = rootElement.querySelectorAll('[data-i18n-title]');
    titles.forEach(el => {
      const key = el.getAttribute('data-i18n-title');
      const translation = this.t(key);
      if (translation && translation !== key) el.title = translation;
    });

    // 4. Universal Auto-Translation for Core UI Elements
    // Scans headings, buttons, sidebar links, nav links, badges, table headers, and labels
    const selectors = [
      '.fc-sidebar-link',
      '.fc-sidebar-label',
      '.fc-nav-link',
      '.fc-kpi-title',
      '.fc-breadcrumb li',
      'button',
      '.fc-btn',
      '.btn',
      'th',
      '.badge',
      '.fc-label',
      'h1', 'h2', 'h3', 'h4', 'h5', 'h6'
    ];

    const targets = rootElement.querySelectorAll(selectors.join(', '));
    targets.forEach(el => {
      // Avoid translating inside language switcher or script tags
      if (el.closest('#fixconnect-lang-selector-widget') || el.closest('.dropdown-menu')) return;

      // Check if element has child elements with icons; extract just the pure text node
      for (const node of el.childNodes) {
        if (node.nodeType === Node.TEXT_NODE) {
          const raw = node.nodeValue.trim();
          if (!raw) continue;

          // If switching to Telugu or Hindi
          if (lang !== 'en') {
            if (this.localDict[raw] && this.localDict[raw][lang]) {
              if (!el.hasAttribute('data-fc-orig-text')) {
                el.setAttribute('data-fc-orig-text', raw);
              }
              node.nodeValue = node.nodeValue.replace(raw, this.localDict[raw][lang]);
            }
          } else {
            // Switching back to English
            const orig = el.getAttribute('data-fc-orig-text');
            if (orig) {
              node.nodeValue = node.nodeValue.replace(raw, orig);
            }
          }
        }
      }
    });

    this.updateSelectorUI();
  }

  async setLanguage(lang) {
    if (!this.supportedLanguages[lang]) return;
    this.currentLang = lang;
    localStorage.setItem('fixconnect_language', lang);

    await this.loadTranslations(lang);
    this.applyTranslations();

    // Sync preference with backend
    try {
      fetch('/api/i18n/preference', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ language_code: lang }),
        credentials: 'include'
      });
    } catch (err) {}

    window.dispatchEvent(new CustomEvent('fixconnect:languageChanged', { detail: { lang } }));
  }

  async syncWithBackend() {
    try {
      const res = await fetch('/api/i18n/preference', { credentials: 'include' });
      if (res.ok) {
        const json = await res.json();
        const pref = json.data && json.data.language_code;
        if (pref && pref !== this.currentLang && this.supportedLanguages[pref]) {
          this.setLanguage(pref);
        }
      }
    } catch (e) {}
  }

  renderLanguageSelector() {
    if (document.getElementById('fixconnect-lang-selector-widget')) return;

    const widget = document.createElement('div');
    widget.id = 'fixconnect-lang-selector-widget';
    widget.className = 'lang-selector-floating';
    widget.innerHTML = `
      <div class="dropdown dropup">
        <button class="btn btn-sm btn-light shadow border d-flex align-items-center gap-1 py-1 px-2.5 rounded-pill" type="button" data-bs-toggle="dropdown" aria-expanded="false" id="lang-dropdown-btn" style="box-shadow: 0 4px 12px rgba(0,0,0,0.15)!important; border-color: #2563eb!important;">
          <span style="font-size: 1rem;">🌐</span>
          <span class="fw-bold text-dark small" id="current-lang-name">${this.supportedLanguages[this.currentLang].native}</span>
        </button>
        <ul class="dropdown-menu dropdown-menu-end shadow border-0 py-1" style="min-width: 150px; font-size: 0.85rem; border-radius: 8px;">
          <li><h6 class="dropdown-header text-uppercase tracking-wider text-muted py-1" style="font-size: 0.7rem;">Select Language</h6></li>
          <li><button class="dropdown-item d-flex justify-content-between align-items-center py-2 ${this.currentLang === 'en' ? 'active' : ''}" type="button" onclick="window.i18n.setLanguage('en')">
            <span>English</span>
            <small class="text-muted">EN</small>
          </button></li>
          <li><button class="dropdown-item d-flex justify-content-between align-items-center py-2 ${this.currentLang === 'te' ? 'active' : ''}" type="button" onclick="window.i18n.setLanguage('te')">
            <span>తెలుగు (Telugu)</span>
            <small class="text-muted">TE</small>
          </button></li>
          <li><button class="dropdown-item d-flex justify-content-between align-items-center py-2 ${this.currentLang === 'hi' ? 'active' : ''}" type="button" onclick="window.i18n.setLanguage('hi')">
            <span>हिन्दी (Hindi)</span>
            <small class="text-muted">HI</small>
          </button></li>
        </ul>
      </div>
    `;

    widget.style.position = 'fixed';
    widget.style.bottom = '20px';
    widget.style.right = '20px';
    widget.style.zIndex = '9999';

    document.body.appendChild(widget);
  }

  updateSelectorUI() {
    const btn = document.getElementById('current-lang-name');
    if (btn && this.supportedLanguages[this.currentLang]) {
      btn.textContent = this.supportedLanguages[this.currentLang].native;
    }

    const items = document.querySelectorAll('#fixconnect-lang-selector-widget .dropdown-item');
    items.forEach(item => {
      const isTarget = item.getAttribute('onclick')?.includes(`'${this.currentLang}'`);
      if (isTarget) item.classList.add('active');
      else item.classList.remove('active');
    });
  }

  checkFirstScreenLanguagePrompt() {
    const hasChosen = localStorage.getItem('fixconnect_language_selected');
    const isEntryPage = window.location.pathname.endsWith('index.html') || window.location.pathname === '/' || window.location.pathname === '';
    if (!hasChosen && (isEntryPage || !localStorage.getItem('fixconnect_language'))) {
      this.openLanguageModal(true);
    }
  }

  openLanguageModal(isFirstScreen = false) {
    let existing = document.getElementById('fc-language-picker-modal');
    if (existing) {
      existing.remove();
    }

    this._stagedLang = this.currentLang;
    const tempSelected = this.currentLang;

    const modal = document.createElement('div');
    modal.id = 'fc-language-picker-modal';
    modal.className = 'fc-lang-first-screen-backdrop';
    modal.innerHTML = `
      <div class="card border-0 shadow-lg p-4" style="max-width: 480px; width: 100%; border-radius: 1.5rem;">
        <div class="text-center mb-3">
          <div class="d-inline-flex align-items-center justify-content-center bg-primary-subtle text-primary rounded-circle mb-2" style="width: 56px; height: 56px; font-size: 1.75rem;">
            <i class="bi bi-translate"></i>
          </div>
          <h4 class="fw-bold text-dark mb-1">Choose Language / భాష / भाषा</h4>
          <p class="text-muted small mb-0">Select your preferred language for all services, bookings, and estimates.</p>
        </div>

        <div class="d-flex flex-column gap-2 mb-4" id="fc-lang-card-list">
          <div class="fc-lang-card-option ${tempSelected === 'en' ? 'selected' : ''}" onclick="window.i18n.selectCardLang('en')">
            <span class="fc-lang-flag">🇬🇧</span>
            <div>
              <strong class="d-block text-dark">English</strong>
              <small class="text-muted">Default Indian English</small>
            </div>
            <i class="bi bi-check-circle-fill fc-lang-check"></i>
          </div>

          <div class="fc-lang-card-option ${tempSelected === 'te' ? 'selected' : ''}" onclick="window.i18n.selectCardLang('te')">
            <span class="fc-lang-flag">🇮🇳</span>
            <div>
              <strong class="d-block text-dark">తెలుగు (Telugu)</strong>
              <small class="text-muted">ఆంధ్రప్రదేశ్ & తెలంగాణ</small>
            </div>
            <i class="bi bi-check-circle-fill fc-lang-check"></i>
          </div>

          <div class="fc-lang-card-option ${tempSelected === 'hi' ? 'selected' : ''}" onclick="window.i18n.selectCardLang('hi')">
            <span class="fc-lang-flag">🇮🇳</span>
            <div>
              <strong class="d-block text-dark">हिन्दी (Hindi)</strong>
              <small class="text-muted">भारत की राजभाषा</small>
            </div>
            <i class="bi bi-check-circle-fill fc-lang-check"></i>
          </div>
        </div>

        <button type="button" class="fc-btn fc-btn-primary w-100 py-3 fw-bold fs-6 rounded-pill" id="fc-lang-confirm-btn" onclick="window.i18n.confirmLanguageChoice()">
          ${tempSelected === 'te' ? 'కొనసాగించండి &rarr;' : (tempSelected === 'hi' ? 'जारी रखें &rarr;' : 'Continue to FixConnect &rarr;')}
        </button>
        ${!isFirstScreen ? `
          <button type="button" class="fc-btn fc-btn-outline w-100 mt-2 py-2 small rounded-pill border-0 text-muted" onclick="document.getElementById('fc-language-picker-modal').remove()">
            Cancel
          </button>
        ` : ''}
      </div>
    `;

    document.body.appendChild(modal);
  }

  selectCardLang(lang) {
    this._stagedLang = lang;
    const cards = document.querySelectorAll('#fc-lang-card-list .fc-lang-card-option');
    cards.forEach(c => {
      const onclickAttr = c.getAttribute('onclick') || '';
      if (onclickAttr.includes(`'${lang}'`)) {
        c.classList.add('selected');
      } else {
        c.classList.remove('selected');
      }
    });

    const btn = document.getElementById('fc-lang-confirm-btn');
    if (btn) {
      if (lang === 'te') btn.innerHTML = 'కొనసాగించండి &rarr;';
      else if (lang === 'hi') btn.innerHTML = 'जारी रखें &rarr;';
      else btn.innerHTML = 'Continue to FixConnect &rarr;';
    }
  }

  async confirmLanguageChoice() {
    const lang = this._stagedLang || this.currentLang || 'en';
    localStorage.setItem('fixconnect_language_selected', 'true');
    await this.setLanguage(lang);
    const modal = document.getElementById('fc-language-picker-modal');
    if (modal) modal.remove();
  }
}

// Global Singleton Initialization
window.i18n = new I18nEngine();
window.t = (key, defaultVal) => window.i18n.t(key, defaultVal);
window.openLanguageModal = (isFirstScreen) => window.i18n.openLanguageModal(isFirstScreen);

