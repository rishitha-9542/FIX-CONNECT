/**
 * FIXCONNECT - Common Frontend Utilities (utils.js)
 * Formatters, Toast notifications, Modal helpers, Status badge generators,
 * and the Phase 1 Floating Role Switcher Widget.
 */

const FCUtils = {
  // Currency Formatter
  formatINR(amount) {
    if (amount === null || amount === undefined) return '₹0';
    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      maximumFractionDigits: 0
    }).format(amount);
  },

  // Date Formatter
  formatDate(dateStr) {
    if (!dateStr) return '';
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-IN', {
      day: '2-digit',
      month: 'short',
      year: 'numeric'
    });
  },

  // Status Badge Component
  getStatusBadge(status) {
    const s = (status || '').toLowerCase();
    const map = {
      booked: { label: 'Booked', class: 'fc-badge-booked' },
      accepted: { label: 'Accepted', class: 'fc-badge-accepted' },
      ontheway: { label: 'On the Way', class: 'fc-badge-ontheway' },
      arrived: { label: 'Arrived', class: 'fc-badge-arrived' },
      inspection: { label: 'Inspecting', class: 'fc-badge-inspection' },
      estimate_given: { label: 'Estimate Given', class: 'fc-badge-estimate' },
      repair_approved: { label: 'Repair Approved', class: 'fc-badge-repairing' },
      in_progress: { label: 'In Progress', class: 'fc-badge-repairing' },
      completed: { label: 'Completed', class: 'fc-badge-completed' },
      deferred: { label: 'Deferred', class: 'fc-badge-deferred' },
      cancelled: { label: 'Cancelled', class: 'fc-badge-cancelled' },
      active: { label: 'Active', class: 'fc-badge-active' },
      pending: { label: 'Pending', class: 'fc-badge-pending' },
      suspended: { label: 'Suspended', class: 'fc-badge-suspended' }
    };

    const conf = map[s] || { label: status, class: 'fc-badge-deferred' };
    return `<span class="fc-badge ${conf.class}"><span class="fc-badge-dot"></span> ${conf.label}</span>`;
  },

  // Toast Notification System
  showToast(message, type = 'info', duration = 3500) {
    let container = document.getElementById('fc-toast-container');
    if (!container) {
      container = document.createElement('div');
      container.id = 'fc-toast-container';
      container.className = 'fc-toast-container';
      document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = `fc-toast fc-toast-${type}`;

    const iconMap = {
      success: 'bi-check-circle-fill text-success',
      warning: 'bi-exclamation-triangle-fill text-warning',
      danger: 'bi-x-circle-fill text-danger',
      info: 'bi-info-circle-fill text-primary'
    };

    toast.innerHTML = `
      <i class="bi ${iconMap[type] || iconMap.info} fs-5"></i>
      <div class="flex-grow-1 font-monospace" style="font-size:0.9rem;">${message}</div>
      <button type="button" class="btn-close btn-close-sm" style="font-size:0.75rem;" aria-label="Close"></button>
    `;

    toast.querySelector('.btn-close').onclick = () => toast.remove();
    container.appendChild(toast);

    setTimeout(() => {
      if (toast.parentElement) {
        toast.style.opacity = '0';
        toast.style.transform = 'translateX(100%)';
        toast.style.transition = 'all 0.3s ease';
        setTimeout(() => toast.remove(), 300);
      }
    }, duration);
  },

  // Modal Control Helpers
  openModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
      modal.classList.add('show');
      document.body.style.overflow = 'hidden';
    }
  },

  closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
      modal.classList.remove('show');
      document.body.style.overflow = '';
    }
  },

  // Setup Role Switcher Helper Toolbar (Injected automatically into Phase 1 pages)
  initRoleSwitcher() {
    if (document.getElementById('fc-role-switcher')) return;

    // Detect path depth to properly resolve links
    const isRoot = window.location.pathname.endsWith('index.html') || window.location.pathname.endsWith('/');
    const prefix = isRoot ? 'frontend/' : '../';

    const switcher = document.createElement('div');
    switcher.id = 'fc-role-switcher';
    switcher.className = 'fc-role-switcher';
    switcher.innerHTML = `
      <span class="fc-role-label">Role Switcher:</span>
      <a href="${prefix}customer/dashboard.html" class="fc-role-btn ${window.location.href.includes('/customer/') ? 'active' : ''}">
        <i class="bi bi-person"></i> Customer
      </a>
      <a href="${prefix}technician/dashboard.html" class="fc-role-btn fc-role-btn-tech ${window.location.href.includes('/technician/') ? 'active' : ''}">
        <i class="bi bi-tools"></i> Technician
      </a>
      <a href="${prefix}admin/dashboard.html" class="fc-role-btn fc-role-btn-admin ${window.location.href.includes('/admin/') ? 'active' : ''}">
        <i class="bi bi-shield-lock"></i> Admin
      </a>
      <button type="button" class="fc-role-btn text-warning" title="Reset Demo Data in LocalStorage" onclick="FCUtils.resetDemoData()">
        <i class="bi bi-arrow-counterclockwise"></i> Reset
      </button>
    `;
    document.body.appendChild(switcher);
  },

  resetDemoData() {
    if (confirm('Reset FixConnect mock data to original defaults? All bookings and edits will be restored.')) {
      if (window.appState) {
        window.appState.resetToDefaults();
        FCUtils.showToast('Demo data reset successfully!', 'success');
        setTimeout(() => window.location.reload(), 600);
      }
    }
  },

  // Setup Mobile Sidebar Drawer Toggle
  initSidebarToggle() {
    const toggleBtn = document.querySelector('.fc-sidebar-toggle-btn');
    const sidebar = document.querySelector('.fc-sidebar');
    let backdrop = document.querySelector('.fc-sidebar-backdrop');

    if (!backdrop && sidebar) {
      backdrop = document.createElement('div');
      backdrop.className = 'fc-sidebar-backdrop';
      document.body.appendChild(backdrop);
    }

    if (toggleBtn && sidebar) {
      toggleBtn.addEventListener('click', () => {
        sidebar.classList.toggle('open');
        backdrop.classList.toggle('show');
      });

      backdrop.addEventListener('click', () => {
        sidebar.classList.remove('open');
        backdrop.classList.remove('show');
      });
    }
  }
};

// Auto-run on DOMContentLoaded
document.addEventListener('DOMContentLoaded', () => {
  FCUtils.initRoleSwitcher();
  FCUtils.initSidebarToggle();
});
