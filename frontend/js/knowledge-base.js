/**
 * FIXCONNECT - Appliance Knowledge Base & Self-Diagnosis Controller (frontend/js/knowledge-base.js)
 * Enables customer self-service troubleshooting, symptom checking, and instant pro dispatch.
 * STRICT ZERO EXTERNAL API DEPENDENCY.
 */

class KnowledgeBaseController {
  constructor() {
    this.articles = [];
    this.selectedCategory = 'ALL';
    this.init();
  }

  async init() {
    this.loadArticles();
    this.renderArticles();
    this.setupSearch();
    this.setupCategoryFilters();
  }

  loadArticles() {
    this.articles = [
      {
        id: 'KB-WM-01',
        category: 'Washing Machine',
        symptom: 'Water is not entering the washing machine drum',
        cause: 'Clogged intake mesh filter or defective dual solenoid inlet valve',
        diy_check: 'Check if household tap is fully open and unscrew inlet hose to clean the rubber mesh screen under running water.',
        severity: 'MEDIUM',
        estimated_cost: '₹750 - ₹1,250'
      },
      {
        id: 'KB-WM-02',
        category: 'Washing Machine',
        symptom: 'Machine produces loud banging/thumping noise during spin cycle',
        cause: 'Worn-out tub suspension shock absorbers or broken spider arm bearings',
        diy_check: 'Ensure machine is leveled flat on floor. Do not wash single heavy bedsheets without balancing towels.',
        severity: 'HIGH',
        estimated_cost: '₹680 - ₹1,800'
      },
      {
        id: 'KB-RF-01',
        category: 'Refrigerator',
        symptom: 'Compressor humming continuously but fridge not cooling',
        cause: 'Burnt PTC starter relay, bad capacitor, or refrigerant gas leakage',
        diy_check: 'Clean condenser coils behind fridge. Listen for clicking sound every 2 minutes which indicates starter relay overload.',
        severity: 'HIGH',
        estimated_cost: '₹450 - ₹1,450'
      },
      {
        id: 'KB-RF-02',
        category: 'Refrigerator',
        symptom: 'Ice buildup in freezer but cooling absent in bottom food cabin',
        cause: 'Failed evaporator defrost timer, bimetal thermostat, or blocked drain duct',
        diy_check: 'Switch off fridge for 4 hours with doors open to melt ice blockage. If problem recurs in 3 days, defrost sensor needs replacement.',
        severity: 'MEDIUM',
        estimated_cost: '₹380 - ₹820'
      },
      {
        id: 'KB-AC-01',
        category: 'Air Conditioner',
        symptom: 'AC blowing normal air instead of cold cooling air',
        cause: 'Defective compressor run capacitor (45uF) or low refrigerant pressure',
        diy_check: 'Check if outdoor unit fan and compressor are spinning. Clean indoor air filters with water spray.',
        severity: 'HIGH',
        estimated_cost: '₹550 - ₹2,400'
      },
      {
        id: 'KB-TV-01',
        category: 'Television',
        symptom: 'TV screen is completely black but channel audio and sound work',
        cause: 'Burned out LED backlight strip array or backlight inverter board failure',
        diy_check: 'Shine a smartphone flashlight closely at the dark screen. If faint menu icons are visible, LCD panel is good and backlights are dead.',
        severity: 'HIGH',
        estimated_cost: '₹1,100 - ₹2,200'
      }
    ];
  }

  renderArticles(items = null) {
    const list = items || this.articles;
    const container = document.getElementById('kbArticlesGrid');
    if (!container) return;

    if (list.length === 0) {
      container.innerHTML = `
        <div class="col-12 text-center py-5 text-muted">
          <i class="bi bi-search fs-2 d-block mb-2 text-secondary"></i>
          <h6>No matching troubleshooting guides found</h6>
          <p class="small">Try searching another appliance symptom or book a doorstep inspection.</p>
        </div>
      `;
      return;
    }

    container.innerHTML = list.map(a => `
      <div class="col-md-6 col-lg-4">
        <div class="fc-card h-100 p-4 d-flex flex-column justify-content-between">
          <div>
            <div class="d-flex justify-content-between align-items-center mb-2">
              <span class="badge bg-primary-subtle text-primary border border-primary-subtle">${a.category}</span>
              <span class="badge ${a.severity === 'HIGH' ? 'bg-danger-subtle text-danger' : 'bg-warning-subtle text-warning-emphasis'} small">${a.severity}</span>
            </div>
            <h6 class="fw-bold text-dark mb-2">${a.symptom}</h6>
            <p class="small text-secondary mb-2"><strong>Probable Cause:</strong> ${a.cause}</p>
            <div class="p-2.5 bg-light rounded small text-muted mb-3 border">
              <strong class="text-dark d-block mb-1"><i class="bi bi-lightbulb text-warning me-1"></i>Safe DIY Check:</strong>
              ${a.diy_check}
            </div>
          </div>
          <div>
            <div class="d-flex justify-content-between align-items-center small text-muted border-top pt-2 mb-3">
              <span>Estimated Fix:</span>
              <strong class="text-dark">${a.estimated_cost}</strong>
            </div>
            <a href="find-service.html?cat=${encodeURIComponent(a.category)}&symptom=${encodeURIComponent(a.symptom)}" class="fc-btn fc-btn-primary fc-btn-sm w-100 text-center">
              Book Specialist for ₹0
            </a>
          </div>
        </div>
      </div>
    `).join('');
  }

  setupSearch() {
    const searchInput = document.getElementById('kbSearchInput');
    if (!searchInput) return;

    searchInput.addEventListener('input', (e) => {
      const q = e.target.value.toLowerCase().trim();
      const filtered = this.articles.filter(a => {
        const matchesCategory = this.selectedCategory === 'ALL' || a.category === this.selectedCategory;
        const matchesQuery = !q || a.symptom.toLowerCase().includes(q) || a.cause.toLowerCase().includes(q) || a.category.toLowerCase().includes(q);
        return matchesCategory && matchesQuery;
      });
      this.renderArticles(filtered);
    });
  }

  setupCategoryFilters() {
    const filterBtns = document.querySelectorAll('.kb-filter-btn');
    filterBtns.forEach(btn => {
      btn.addEventListener('click', (e) => {
        filterBtns.forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        this.selectedCategory = btn.getAttribute('data-category') || 'ALL';

        const q = (document.getElementById('kbSearchInput')?.value || '').toLowerCase().trim();
        const filtered = this.articles.filter(a => {
          const matchesCategory = this.selectedCategory === 'ALL' || a.category === this.selectedCategory;
          const matchesQuery = !q || a.symptom.toLowerCase().includes(q) || a.cause.toLowerCase().includes(q);
          return matchesCategory && matchesQuery;
        });
        this.renderArticles(filtered);
      });
    });
  }
}

document.addEventListener('DOMContentLoaded', () => {
  window.fcKB = new KnowledgeBaseController();
});
