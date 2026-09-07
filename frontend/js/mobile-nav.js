/**
 * FIXCONNECT - Mobile Application Experience Controller (frontend/js/mobile-nav.js)
 * Implements bottom navigation bar for mobile screens (<=768px), offcanvas drawer navigation,
 * and touch-friendly interaction patterns.
 * STRICT ZERO EXTERNAL API DEPENDENCY.
 */

class MobileNavigationController {
  constructor() {
    this.userRole = this.detectUserRole();
    this.init();
  }

  detectUserRole() {
    const path = window.location.pathname.toLowerCase();
    if (path.includes('/technician/')) return 'TECHNICIAN';
    if (path.includes('/admin/')) return 'ADMIN';
    return 'CUSTOMER';
  }

  init() {
    this.injectMobileBottomNav();
    this.setupSidebarDrawer();
  }

  injectMobileBottomNav() {
    if (document.getElementById('fc-mobile-bottom-bar')) return;

    const nav = document.createElement('nav');
    nav.id = 'fc-mobile-bottom-bar';
    nav.className = 'fc-mobile-bottom-nav d-md-none';

    let items = [];
    if (this.userRole === 'CUSTOMER') {
      items = [
        { label: 'Home', icon: 'bi-house-door', link: 'dashboard.html' },
        { label: 'Book', icon: 'bi-plus-circle-fill text-primary fs-4', link: 'find-service.html' },
        { label: 'Track', icon: 'bi-compass', link: 'track-booking.html?id=BK-8021' },
        { label: 'Profile', icon: 'bi-person', link: 'profile.html' }
      ];
    } else if (this.userRole === 'TECHNICIAN') {
      items = [
        { label: 'Console', icon: 'bi-grid-fill', link: 'dashboard.html' },
        { label: 'Requests', icon: 'bi-inbox-fill', link: 'requests.html' },
        { label: 'Active Job', icon: 'bi-tools text-warning fs-4', link: 'active-job.html' },
        { label: 'Profile', icon: 'bi-person', link: 'profile.html' }
      ];
    } else {
      items = [
        { label: 'Overview', icon: 'bi-speedometer2', link: 'dashboard.html' },
        { label: 'Bookings', icon: 'bi-calendar-range', link: 'bookings.html' },
        { label: 'Pros', icon: 'bi-person-check', link: 'technicians.html' },
        { label: 'Reports', icon: 'bi-bar-chart-line', link: 'reports.html' }
      ];
    }

    const currentFile = window.location.pathname.split('/').pop() || 'dashboard.html';

    nav.innerHTML = `
      <div class="d-flex justify-content-around align-items-center py-2 bg-white border-top shadow-lg" style="min-height: 60px;">
        ${items.map(it => {
          const isActive = it.link.includes(currentFile);
          return `
            <a href="${it.link}" class="d-flex flex-column align-items-center text-decoration-none ${isActive ? 'text-primary fw-bold' : 'text-muted'}" style="font-size: 0.75rem; width: 25%;">
              <i class="bi ${it.icon} mb-1" style="font-size: 1.25rem;"></i>
              <span>${it.label}</span>
            </a>
          `;
        }).join('')}
      </div>
    `;

    nav.style.position = 'fixed';
    nav.style.bottom = '0';
    nav.style.left = '0';
    nav.style.width = '100%';
    nav.style.zIndex = '9990';

    document.body.appendChild(nav);

    // Add extra padding at bottom of main content so it doesn't get hidden behind bottom bar
    const mainContent = document.querySelector('.fc-main-content, main');
    if (mainContent) {
      mainContent.style.paddingBottom = '75px';
    }
  }

  setupSidebarDrawer() {
    const toggleBtn = document.querySelector('.fc-sidebar-toggle-btn');
    const sidebar = document.querySelector('.fc-sidebar');

    if (toggleBtn && sidebar) {
      toggleBtn.addEventListener('click', () => {
        sidebar.classList.toggle('open');
      });

      // Close sidebar when clicking outside on mobile
      document.addEventListener('click', (e) => {
        if (sidebar.classList.contains('open') && !sidebar.contains(e.target) && !toggleBtn.contains(e.target)) {
          sidebar.classList.remove('open');
        }
      });
    }
  }
}

document.addEventListener('DOMContentLoaded', () => {
  window.fcMobileNav = new MobileNavigationController();
});
