/**
 * FIXCONNECT - Unified REST API Client (frontend/js/api.js)
 * Seamlessly integrates Phase 1 frontend with Phase 2 Flask backend.
 * Zero external API dependencies. All requests route to /api/...
 */

// Dynamically determine backend URL (supports Flask server, localhost, 127.0.0.1, or file:// preview)
const API_BASE_URL = (function() {
  if (typeof window === 'undefined') return 'http://127.0.0.1:5000/api';
  const origin = window.location.origin;
  if (!origin || origin === 'null' || window.location.protocol === 'file:') {
    return 'http://127.0.0.1:5000/api';
  }
  if (origin.includes('localhost') || origin.includes('127.0.0.1')) {
    return `${origin}/api`;
  }
  return '/api';
})();

class ApiClient {
  constructor() {
    this.baseUrl = API_BASE_URL;
  }

  async request(endpoint, options = {}) {
    const url = `${this.baseUrl}${endpoint}`;
    const token = (typeof sessionStorage !== 'undefined')
      ? sessionStorage.getItem('fixconnect_access_token')
      : null;
    const headers = {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
      ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
      ...(options.headers || {})
    };

    const config = {
      ...options,
      headers,
      credentials: 'include' // Transmits session cookies across requests
    };

    if (config.body && typeof config.body === 'object') {
      config.body = JSON.stringify(config.body);
    }

    try {
      const response = await fetch(url, config);
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        const error = new Error(data.message || `Request failed with status ${response.status}`);
        error.status = response.status;
        error.data = data;
        throw error;
      }
      return data;
    } catch (error) {
      console.warn(`[FixConnect API] ${options.method || 'GET'} ${endpoint} failed:`, error.message);
      throw error;
    }
  }

  get(endpoint, params = {}) {
    const query = new URLSearchParams(params).toString();
    const url = query ? `${endpoint}?${query}` : endpoint;
    return this.request(url, { method: 'GET' });
  }

  post(endpoint, body = {}) {
    return this.request(endpoint, { method: 'POST', body });
  }

  put(endpoint, body = {}) {
    return this.request(endpoint, { method: 'PUT', body });
  }

  delete(endpoint) {
    return this.request(endpoint, { method: 'DELETE' });
  }

  // Auth endpoints & Session Guards
  auth = {
    login: async (email, password, role) => {
      const res = await this.post('/auth/login', { email, password, role });
      if (res && res.data && res.data.user) {
        if (res.data.access_token && typeof sessionStorage !== 'undefined') {
          sessionStorage.setItem('fixconnect_access_token', res.data.access_token);
        }
        localStorage.setItem('fixconnect_user', JSON.stringify(res.data.user));
        if (res.data.profile) {
          localStorage.setItem('fixconnect_profile', JSON.stringify(res.data.profile));
        }
      }
      return res;
    },

    registerCustomer: async (data) => {
      const res = await this.post('/auth/register/customer', data);
      if (res && res.data && res.data.user) {
        if (res.data.access_token && typeof sessionStorage !== 'undefined') {
          sessionStorage.setItem('fixconnect_access_token', res.data.access_token);
        }
        localStorage.setItem('fixconnect_user', JSON.stringify(res.data.user));
        const prof = res.data.profile || res.data.customer;
        if (prof) {
          localStorage.setItem('fixconnect_profile', JSON.stringify(prof));
        }
      }
      return res;
    },

    registerTechnician: async (data) => {
      const res = await this.post('/auth/register/technician', data);
      if (res && res.data && res.data.user) {
        if (res.data.access_token && typeof sessionStorage !== 'undefined') {
          sessionStorage.setItem('fixconnect_access_token', res.data.access_token);
        }
        localStorage.setItem('fixconnect_user', JSON.stringify(res.data.user));
        const prof = res.data.profile || res.data.technician;
        if (prof) {
          localStorage.setItem('fixconnect_profile', JSON.stringify(prof));
        }
      }
      return res;
    },

    logout: async () => {
      try {
        await this.post('/auth/logout');
      } catch (e) {
        console.warn('Logout API error:', e);
      } finally {
        if (typeof sessionStorage !== 'undefined') {
          sessionStorage.removeItem('fixconnect_access_token');
        }
        localStorage.removeItem('fixconnect_user');
        localStorage.removeItem('fixconnect_profile');
      }
    },

    logoutAndRedirect: async (role = 'CUSTOMER') => {
      await this.auth.logout();
      if (role === 'ADMIN') {
        window.location.href = '../auth/admin-login.html';
      } else if (role === 'TECHNICIAN') {
        window.location.href = '../auth/technician-login.html';
      } else {
        window.location.href = '../auth/customer-login.html';
      }
    },

    forgotPassword: (identifier) => this.post('/auth/forgot-password', { identifier }),

    verifyResetToken: (token) => this.post('/auth/verify-reset-token', { token }),

    resetPassword: (token, newPassword) => this.post('/auth/reset-password', { token, new_password: newPassword }),

    getMe: async () => {
      const res = await this.get('/auth/me');
      if (res && res.data && res.data.user) {
        localStorage.setItem('fixconnect_user', JSON.stringify(res.data.user));
        if (res.data.profile) {
          localStorage.setItem('fixconnect_profile', JSON.stringify(res.data.profile));
        }
      }
      return res;
    },

    getCurrentUser: () => {
      try {
        const userJson = localStorage.getItem('fixconnect_user');
        return userJson ? JSON.parse(userJson) : null;
      } catch (e) {
        return null;
      }
    },

    getCurrentProfile: () => {
      try {
        const profJson = localStorage.getItem('fixconnect_profile');
        return profJson ? JSON.parse(profJson) : null;
      } catch (e) {
        return null;
      }
    },

    requireAuth: async (expectedRole = null) => {
      try {
        const res = await this.get('/auth/me');
        if (!res || !res.data || !res.data.user) {
          throw new Error('Not authenticated');
        }
        const user = res.data.user;
        const profile = res.data.profile;
        localStorage.setItem('fixconnect_user', JSON.stringify(user));
        if (profile) {
          localStorage.setItem('fixconnect_profile', JSON.stringify(profile));
        }

        if (expectedRole && user.role !== expectedRole) {
          console.warn('Role mismatch: Expected', expectedRole, 'got', user.role);
          if (user.role === 'CUSTOMER') window.location.href = '../customer/dashboard.html';
          else if (user.role === 'TECHNICIAN') window.location.href = '../technician/dashboard.html';
          else if (user.role === 'ADMIN') window.location.href = '../admin/dashboard.html';
          return null;
        }

        return { user, profile };
      } catch (err) {
        console.warn('Auth guard triggered redirect:', err.message);
        const loginPage = expectedRole === 'ADMIN'
          ? '../auth/admin-login.html'
          : (expectedRole === 'TECHNICIAN' ? '../auth/technician-login.html' : '../auth/customer-login.html');
        window.location.href = loginPage;
        return null;
      }
    }
  };

  // Customer endpoints
  customer = {
    getDashboard: () => this.get('/customer/dashboard'),
    getProfile: () => this.get('/customer/profile'),
    updateProfile: (data) => this.put('/customer/profile', data),
    getBookings: () => this.get('/customer/bookings'),
    getRepairs: () => this.get('/customer/repairs')
  };

  // Technician endpoints
  technician = {
    getDashboard: () => this.get('/technician/dashboard'),
    getProfile: () => this.get('/technician/profile'),
    updateProfile: (data) => this.put('/technician/profile', data),
    getRequests: () => this.get('/technician/requests'),
    acceptBooking: (bookingId) => this.post(`/technician/requests/${bookingId}/accept`),
    rejectBooking: (bookingId, reason) => this.post(`/technician/requests/${bookingId}/reject`, { reason }),
    getActiveJob: () => this.get('/technician/active-job'),
    getEarnings: () => this.get('/technician/earnings'),
    getReliability: () => this.get('/technician/reliability')
  };

  // Admin endpoints
  admin = {
    getDashboard: () => this.get('/admin/dashboard'),
    getCustomers: () => this.get('/admin/customers'),
    getTechnicians: () => this.get('/admin/technicians'),
    verifyTechnician: (techId, approve, reason) => this.post(`/admin/technicians/${techId}/verify`, { approve, reason }),
    setTechnicianStatus: (techId, status) => this.post(`/admin/technicians/${techId}/status`, { status }),
    getKnowledgeBase: () => this.get('/admin/knowledge-base'),
    getAuditLogs: (params) => this.get('/audit/logs', params),
    getPlatformMetrics: () => this.get('/analytics/platform-kpis')
  };

  // Technician search & discovery (Haversine distance & ranking)
  technicians = {
    getAll: () => this.get('/technicians'),
    getNearby: (lat, lon, radius_km, category, available_only) => this.get('/technicians/nearby', { lat, lon, radius_km, category, available_only }),
    getRecommended: (lat, lon, category, sort_by) => this.get('/technicians/recommend', { lat, lon, category, sort_by }),
    getProfile: (techId) => this.get(`/technicians/${techId}`)
  };

  // Bookings
  bookings = {
    create: (data) => this.post('/bookings', data), // Enforces 0 INR fee
    get: (bookingId) => this.get(`/bookings/${bookingId}`),
    updateStatus: (bookingId, status, notes) => this.put(`/bookings/${bookingId}/status`, { status, notes })
  };

  // Inspections
  inspections = {
    create: (data) => this.post('/inspections', data),
    get: (bookingId) => this.get(`/inspections/${bookingId}`)
  };

  // Estimates
  estimates = {
    create: (data) => this.post('/estimates', data),
    submitDecision: (bookingId, decision, notes) => this.post(`/estimates/${bookingId}/decision`, { decision, notes }),
    get: (bookingId) => this.get(`/estimates/${bookingId}`)
  };

  // Payments
  payments = {
    pay: (bookingId, method) => this.post('/payments', { booking_id: bookingId, payment_method: method }),
    getReceipt: (txId) => this.get(`/payments/${txId}`),
    getByBooking: (bookingId) => this.get(`/payments/booking/${bookingId}`)
  };

  // Complaints & Warranty
  complaints = {
    create: (data) => this.post('/complaints', data),
    reportRepeatProblem: (data) => this.post('/complaints/repeat-problem', data),
    get: (complaintId) => this.get(`/complaints/${complaintId}`)
  };

  // Reviews
  reviews = {
    submit: (data) => this.post('/reviews', data),
    getByTechnician: (techId) => this.get(`/reviews/technician/${techId}`)
  };

  // Notifications
  notifications = {
    getAll: (unreadOnly = false) => this.get('/notifications', { unread: unreadOnly }),
    getUnreadCount: () => this.get('/notifications/unread-count'),
    markRead: (id) => this.put(`/notifications/${id}/read`),
    markAllRead: () => this.put('/notifications/read-all')
  };

  // Reliability
  reliability = {
    get: (techId) => this.get(`/reliability/${techId}`),
    reportNoShow: (bookingId, reason) => this.post('/reliability/report-no-show', { booking_id: bookingId, reason }),
    reportLate: (bookingId, delayMinutes, reason) => this.post('/reliability/report-late', { booking_id: bookingId, delay_minutes: delayMinutes, reason })
  };

  // Disputes & Claims
  disputes = {
    create: (data) => this.post('/disputes', data),
    get: (disputeId) => this.get(`/disputes/${disputeId}`),
    getAll: (params) => this.get('/disputes', params),
    resolve: (disputeId, data) => this.post(`/disputes/${disputeId}/resolve`, data)
  };

  // Spare Parts Inventory
  inventory = {
    getAll: (params) => this.get('/inventory/parts', params),
    getById: (id) => this.get(`/inventory/parts/${id}`),
    checkCompatibility: (partId, model) => this.get(`/inventory/parts/${partId}/compatibility`, { model })
  };

  // Smart Scheduler
  scheduler = {
    getSlots: (date, category) => this.get('/scheduler/slots', { date, category }),
    reserveSlot: (data) => this.post('/scheduler/reserve', data)
  };
}

// Global Singleton Initialization
window.FixConnectApi = new ApiClient();
window.api = window.FixConnectApi;
