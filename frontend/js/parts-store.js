/**
 * FIXCONNECT - Spare Parts Catalog & Compatibility Controller (frontend/js/parts-store.js)
 * Genuine OEM spare parts browser, model compatibility validator, and transparent price ledger.
 * 100% offline client-side functionality.
 */

class PartsStoreController {
    constructor() {
        this.catalog = [];
        this.cart = [];
        this.activeCategory = 'ALL';
        this.activeBrand = 'ALL';
        this.searchQuery = '';
        this.init();
    }

    async init() {
        this.loadSampleCatalog();
        this.bindEvents();
        this.renderCatalog();
        this.updateCartBadge();
    }

    bindEvents() {
        const searchInput = document.getElementById('partsSearchInput');
        if (searchInput) {
            searchInput.addEventListener('input', (e) => {
                this.searchQuery = e.target.value.toLowerCase().trim();
                this.renderCatalog();
            });
        }

        const categoryFilter = document.getElementById('partsCategoryFilter');
        if (categoryFilter) {
            categoryFilter.addEventListener('change', (e) => {
                this.activeCategory = e.target.value;
                this.renderCatalog();
            });
        }

        const brandFilter = document.getElementById('partsBrandFilter');
        if (brandFilter) {
            brandFilter.addEventListener('change', (e) => {
                this.activeBrand = e.target.value;
                this.renderCatalog();
            });
        }

        const checkoutBtn = document.getElementById('partsCheckoutBtn');
        if (checkoutBtn) {
            checkoutBtn.addEventListener('click', () => this.handleCheckout());
        }
    }

    loadSampleCatalog() {
        this.catalog = [
            {
                sku: 'VAL-WM-SOL-220',
                name: 'Dual Solenoid Water Inlet Valve 220V',
                category: 'Washing Machine',
                brands: ['Samsung', 'LG', 'Whirlpool', 'IFB', 'Bosch'],
                models: ['Front Load 6kg-9kg', 'Top Load Digital Inverter'],
                basePrice: 750,
                gstRate: 18,
                mrp: 885,
                stock: 45,
                warrantyMonths: 6,
                warehouse: 'Auto Nagar Hub',
                shelf: 'WM-VLV-02',
                image: 'https://images.unsplash.com/photo-1581092160607-ee22621dd758?w=300&auto=format&fit=crop&q=80'
            },
            {
                sku: 'PMP-WM-DRN-30W',
                name: 'Direct Drive Synchronous Drain Pump 30W',
                category: 'Washing Machine',
                brands: ['Samsung', 'LG', 'Whirlpool', 'Godrej'],
                models: ['All automatic top/front load washing machines'],
                basePrice: 950,
                gstRate: 18,
                mrp: 1121,
                stock: 32,
                warrantyMonths: 6,
                warehouse: 'Auto Nagar Hub',
                shelf: 'WM-PMP-01',
                image: 'https://images.unsplash.com/photo-1581092335397-9583fe92d232?w=300&auto=format&fit=crop&q=80'
            },
            {
                sku: 'SHK-WM-ABS-PR',
                name: 'Tub Suspension Shock Absorber Struts 100N (Pair)',
                category: 'Washing Machine',
                brands: ['Samsung', 'LG', 'Bosch', 'IFB'],
                models: ['Front load washing machine dampening struts 100N'],
                basePrice: 680,
                gstRate: 18,
                mrp: 802,
                stock: 28,
                warrantyMonths: 6,
                warehouse: 'Auto Nagar Hub',
                shelf: 'WM-SUS-01',
                image: 'https://images.unsplash.com/photo-1581092580497-e0d23cbdf1dc?w=300&auto=format&fit=crop&q=80'
            },
            {
                sku: 'RLY-RF-PTC-OLP',
                name: 'Inverter Compressor PTC Starter Relay & OLP Kit',
                category: 'Refrigerator',
                brands: ['Samsung', 'LG', 'Whirlpool', 'Haier', 'Godrej'],
                models: ['Single door & double door frost-free refrigerators'],
                basePrice: 450,
                gstRate: 18,
                mrp: 531,
                stock: 60,
                warrantyMonths: 3,
                warehouse: 'One Town Depo',
                shelf: 'RF-RLY-02',
                image: 'https://images.unsplash.com/photo-1584267385494-9fdd9a71ad75?w=300&auto=format&fit=crop&q=80'
            },
            {
                sku: 'THM-RF-DEF-FUS',
                name: 'Frost-Free Evaporator Defrost Bi-Metal & 72C Fuse',
                category: 'Refrigerator',
                brands: ['Samsung', 'LG', 'Whirlpool', 'Panasonic'],
                models: ['Frost-free bottom & top freezer compartments'],
                basePrice: 380,
                gstRate: 18,
                mrp: 448,
                stock: 50,
                warrantyMonths: 3,
                warehouse: 'One Town Depo',
                shelf: 'RF-THM-01',
                image: 'https://images.unsplash.com/photo-1581092162384-8987c1d64718?w=300&auto=format&fit=crop&q=80'
            },
            {
                sku: 'CAP-AC-RUN-45U',
                name: 'Dual Run Compressor Motor Capacitor (45uF + 5uF)',
                category: 'Air Conditioner',
                brands: ['Voltas', 'Blue Star', 'Carrier', 'LG', 'Lloyd'],
                models: ['1.5 Ton Split and Window Air Conditioners'],
                basePrice: 550,
                gstRate: 18,
                mrp: 649,
                stock: 75,
                warrantyMonths: 6,
                warehouse: 'Governorpet Store',
                shelf: 'AC-CAP-01',
                image: 'https://images.unsplash.com/photo-1581092334651-ddf26d9a09d0?w=300&auto=format&fit=crop&q=80'
            },
            {
                sku: 'SEN-AC-THM-10K',
                name: 'Dual Thermistor Room & Coil Sensor Set 10k',
                category: 'Air Conditioner',
                brands: ['Voltas', 'Daikin', 'Blue Star', 'LG'],
                models: ['All split AC indoor evaporator units'],
                basePrice: 320,
                gstRate: 18,
                mrp: 378,
                stock: 85,
                warrantyMonths: 6,
                warehouse: 'Governorpet Store',
                shelf: 'AC-SEN-01',
                image: 'https://images.unsplash.com/photo-1581092160607-ee22621dd758?w=300&auto=format&fit=crop&q=80'
            },
            {
                sku: 'MAG-MW-2M214',
                name: 'Universal Microwave High-Voltage Magnetron 2M214',
                category: 'Microwave',
                brands: ['LG', 'Samsung', 'IFB', 'Panasonic', 'Godrej'],
                models: ['Solo and Convection microwave ovens 800W-1000W'],
                basePrice: 1350,
                gstRate: 18,
                mrp: 1593,
                stock: 22,
                warrantyMonths: 6,
                warehouse: 'Auto Nagar Hub',
                shelf: 'MW-MAG-01',
                image: 'https://images.unsplash.com/photo-1584267385494-9fdd9a71ad75?w=300&auto=format&fit=crop&q=80'
            },
            {
                sku: 'MEM-RO-FIL-75G',
                name: '75 GPD Thin Film Composite (TFC) RO Membrane',
                category: 'Water Purifier',
                brands: ['Kent', 'Aquaguard', 'Pureit', 'Livpure'],
                models: ['All domestic RO purifiers TDS up to 1500 ppm'],
                basePrice: 850,
                gstRate: 18,
                mrp: 1003,
                stock: 50,
                warrantyMonths: 12,
                warehouse: 'Governorpet Store',
                shelf: 'RO-MEM-01',
                image: 'https://images.unsplash.com/photo-1581092162384-8987c1d64718?w=300&auto=format&fit=crop&q=80'
            }
        ];
    }

    renderCatalog() {
        const grid = document.getElementById('partsCatalogGrid');
        if (!grid) return;

        const filtered = this.catalog.filter(p => {
            const matchCat = this.activeCategory === 'ALL' || p.category === this.activeCategory;
            const matchBrand = this.activeBrand === 'ALL' || p.brands.includes(this.activeBrand);
            const matchQuery = !this.searchQuery ||
                p.name.toLowerCase().includes(this.searchQuery) ||
                p.sku.toLowerCase().includes(this.searchQuery) ||
                p.category.toLowerCase().includes(this.searchQuery);
            return matchCat && matchBrand && matchQuery;
        });

        if (filtered.length === 0) {
            grid.innerHTML = `
                <div class="col-span-full py-12 text-center text-slate-400">
                    <p class="text-3xl mb-2">🔍</p>
                    <p class="font-semibold text-slate-600 dark:text-slate-300">No matching spare parts found</p>
                    <p class="text-sm">Try clearing your search query or selecting ALL categories.</p>
                </div>
            `;
            return;
        }

        grid.innerHTML = filtered.map(item => `
            <div class="bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 overflow-hidden shadow-sm hover:shadow-md transition flex flex-col justify-between">
                <div class="p-5">
                    <div class="flex items-center justify-between text-xs font-bold mb-2">
                        <span class="text-primary-600 bg-primary-50 dark:bg-primary-950/40 px-2.5 py-1 rounded-md">
                            ${item.category}
                        </span>
                        <span class="text-emerald-600 bg-emerald-50 dark:bg-emerald-950/40 px-2.5 py-1 rounded-md">
                            ${item.stock} in stock
                        </span>
                    </div>
                    <h4 class="font-bold text-slate-900 dark:text-white text-base line-clamp-2 mb-1">
                        ${item.name}
                    </h4>
                    <p class="text-xs text-slate-400 font-mono mb-3">SKU: ${item.sku}</p>

                    <div class="text-xs text-slate-500 dark:text-slate-400 space-y-1 mb-4 bg-slate-50 dark:bg-slate-900/50 p-3 rounded-xl border border-slate-100 dark:border-slate-800">
                        <div class="flex justify-between">
                            <span>Compatible:</span>
                            <span class="font-semibold text-slate-700 dark:text-slate-200 truncate max-w-[150px]">${item.brands.join(', ')}</span>
                        </div>
                        <div class="flex justify-between">
                            <span>Warranty:</span>
                            <span class="font-semibold text-emerald-600">${item.warrantyMonths} Months</span>
                        </div>
                        <div class="flex justify-between">
                            <span>Warehouse:</span>
                            <span class="text-slate-600 dark:text-slate-300">${item.warehouse}</span>
                        </div>
                    </div>
                </div>

                <div class="px-5 pb-5 pt-3 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between">
                    <div>
                        <span class="text-xl font-extrabold text-slate-900 dark:text-white">₹${item.mrp}</span>
                        <span class="text-xs text-slate-400 block">(incl. 18% GST)</span>
                    </div>
                    <button onclick="window.fcPartsStore.addToCart('${item.sku}')" class="px-4 py-2 bg-primary-600 hover:bg-primary-700 text-white text-sm font-bold rounded-xl transition shadow-sm flex items-center gap-1.5">
                        <span>+ Add</span>
                    </button>
                </div>
            </div>
        `).join('');
    }

    addToCart(sku) {
        const item = this.catalog.find(p => p.sku === sku);
        if (!item) return;

        const existing = this.cart.find(c => c.sku === sku);
        if (existing) {
            existing.qty += 1;
        } else {
            this.cart.push({ ...item, qty: 1 });
        }

        this.updateCartBadge();
        this.renderCartModal();
    }

    updateCartBadge() {
        const totalItems = this.cart.reduce((sum, i) => sum + i.qty, 0);
        const badge = document.getElementById('partsCartCountBadge');
        if (badge) {
            badge.innerText = totalItems;
            badge.classList.toggle('hidden', totalItems === 0);
        }
    }

    renderCartModal() {
        const cartList = document.getElementById('partsCartItemsList');
        const cartTotalEl = document.getElementById('partsCartGrandTotal');
        if (!cartList) return;

        if (this.cart.length === 0) {
            cartList.innerHTML = `<p class="text-slate-400 text-center py-6 text-sm">Your cart is empty.</p>`;
            if (cartTotalEl) cartTotalEl.innerText = '₹0';
            return;
        }

        let total = 0;
        cartList.innerHTML = this.cart.map(item => {
            const itemTotal = item.mrp * item.qty;
            total += itemTotal;
            return `
                <div class="flex items-center justify-between py-2.5 border-b border-slate-100 dark:border-slate-800 text-sm">
                    <div class="pr-2">
                        <p class="font-bold text-slate-800 dark:text-slate-200 line-clamp-1">${item.name}</p>
                        <p class="text-xs text-slate-400 font-mono">₹${item.mrp} x ${item.qty}</p>
                    </div>
                    <div class="flex items-center gap-2">
                        <span class="font-extrabold text-slate-900 dark:text-white">₹${itemTotal}</span>
                        <button onclick="window.fcPartsStore.removeFromCart('${item.sku}')" class="text-rose-500 hover:text-rose-700 text-xs px-1.5 py-1">✕</button>
                    </div>
                </div>
            `;
        }).join('');

        if (cartTotalEl) cartTotalEl.innerText = `₹${total}`;
    }

    removeFromCart(sku) {
        this.cart = this.cart.filter(c => c.sku !== sku);
        this.updateCartBadge();
        this.renderCartModal();
    }

    handleCheckout() {
        if (this.cart.length === 0) {
            alert('Your cart is empty.');
            return;
        }
        alert('Order placed successfully! Spare parts will be dispatched from our Vijayawada Auto Nagar warehouse.');
        this.cart = [];
        this.updateCartBadge();
        this.renderCartModal();
    }
}

document.addEventListener('DOMContentLoaded', () => {
    window.fcPartsStore = new PartsStoreController();
});
