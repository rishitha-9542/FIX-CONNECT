/**
 * FIXCONNECT - Customer Notification Center & Trilingual Channel Preferences Controller
 * Connects customer/notifications.html to /api/notifications/... endpoints.
 */

(function () {
    'use strict';

    function resolveApiBaseUrl() {
        if (typeof window === 'undefined') return 'http://127.0.0.1:5000/api';
        const origin = window.location.origin;
        if (!origin || origin === 'null' || window.location.protocol === 'file:') {
            return 'http://127.0.0.1:5000/api';
        }
        if (origin.includes('localhost') || origin.includes('127.0.0.1')) {
            return `${origin}/api`;
        }
        return '/api';
    }

    function escapeHtml(value) {
        return String(value ?? '')
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    function authHeaders() {
        const token = (typeof sessionStorage !== 'undefined')
            ? sessionStorage.getItem('fixconnect_access_token')
            : null;
        return {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            ...(token ? { 'Authorization': `Bearer ${token}` } : {})
        };
    }

    class NotificationsCenterController {
        constructor() {
            this.apiBase = resolveApiBaseUrl();
            this.unreadOnly = false;
            this.init();
        }

        async init() {
            this.bindEvents();
            await Promise.all([
                this.loadNotifications(),
                this.loadPreferences()
            ]);
        }

        bindEvents() {
            document.getElementById('btnMarkAllNotifsTop')?.addEventListener('click', () => this.markAllRead());
            document.getElementById('btnSaveNotifPrefs')?.addEventListener('click', () => this.savePreferences());
            document.getElementById('btnFilterAllNotifs')?.addEventListener('click', () => {
                this.unreadOnly = false;
                this.loadNotifications();
            });
            document.getElementById('btnFilterUnreadNotifs')?.addEventListener('click', () => {
                this.unreadOnly = true;
                this.loadNotifications();
            });
        }

        showAlert(message, type = 'info') {
            const box = document.getElementById('notifFeedbackAlert');
            if (!box) return;
            box.style.display = 'block';
            box.className = `alert alert-${type} mb-3`;
            box.textContent = message;
        }

        async loadNotifications() {
            const container = document.getElementById('notifFullList');
            const badge = document.getElementById('lblUnreadCounterBadge');
            try {
                const [listResp, countResp] = await Promise.all([
                    fetch(`${this.apiBase}/notifications?unread=${this.unreadOnly}`, {
                        headers: authHeaders(),
                        credentials: 'include'
                    }),
                    fetch(`${this.apiBase}/notifications/unread-count`, {
                        headers: authHeaders(),
                        credentials: 'include'
                    })
                ]);

                const listPayload = await listResp.json();
                const countPayload = await countResp.json();
                if (!listResp.ok) throw new Error(listPayload.message || `HTTP ${listResp.status}`);

                if (badge && countPayload.data) {
                    badge.textContent = `${Number(countPayload.data.unread_count || 0)} Unread`;
                }

                const items = Array.isArray(listPayload.data) ? listPayload.data : [];
                if (!container) return;
                if (!items.length) {
                    container.innerHTML = '<div class="p-4 text-center text-muted">No notifications found for this filter.</div>';
                    return;
                }

                container.innerHTML = '';
                items.forEach(n => {
                    const row = document.createElement('div');
                    row.className = `p-4 border-bottom d-flex align-items-start gap-3 ${n.is_read ? 'bg-white' : 'bg-primary-subtle'}`;
                    row.innerHTML = `
                        <div class="rounded-circle ${n.is_read ? 'bg-light text-secondary' : 'bg-primary text-white'} d-flex align-items-center justify-content-center flex-shrink-0" style="width:44px;height:44px;font-size:1.2rem;">
                            <i class="bi bi-bell-fill"></i>
                        </div>
                        <div class="flex-grow-1 min-w-0">
                            <div class="d-flex align-items-center justify-content-between mb-1">
                                <h6 class="fw-bold text-dark mb-0">${escapeHtml(n.title)}</h6>
                                <span class="text-muted small">${escapeHtml((n.created_at || '').slice(0, 16).replace('T', ' '))}</span>
                            </div>
                            <p class="text-secondary small mb-2">${escapeHtml(n.message)}</p>
                            <div class="d-flex gap-2">
                                ${n.link_url ? `<a href="${escapeHtml(n.link_url)}" class="fc-btn fc-btn-primary fc-btn-sm py-1">Open Details &rarr;</a>` : ''}
                                ${!n.is_read ? `<button type="button" class="btn btn-link btn-sm text-decoration-none p-0 text-muted" data-read-id="${Number(n.id)}">Mark as read</button>` : ''}
                            </div>
                        </div>
                        ${!n.is_read ? '<span class="badge bg-danger rounded-pill">NEW</span>' : ''}
                    `;
                    const btnRead = row.querySelector('button[data-read-id]');
                    if (btnRead) {
                        btnRead.addEventListener('click', () => this.markOneRead(n.id));
                    }
                    container.appendChild(row);
                });
            } catch (err) {
                if (container) {
                    container.innerHTML = `<div class="p-4 text-center text-danger">Unable to load notifications: ${escapeHtml(err.message)}</div>`;
                }
            }
        }

        async markOneRead(notifId) {
            try {
                const resp = await fetch(`${this.apiBase}/notifications/${Number(notifId)}/read`, {
                    method: 'PUT',
                    headers: authHeaders(),
                    credentials: 'include'
                });
                const payload = await resp.json();
                if (!resp.ok) throw new Error(payload.message || `HTTP ${resp.status}`);
                await this.loadNotifications();
            } catch (err) {
                this.showAlert(`Failed to mark notification read: ${err.message}`, 'danger');
            }
        }

        async markAllRead() {
            try {
                const resp = await fetch(`${this.apiBase}/notifications/read-all`, {
                    method: 'PUT',
                    headers: authHeaders(),
                    credentials: 'include'
                });
                const payload = await resp.json();
                if (!resp.ok) throw new Error(payload.message || `HTTP ${resp.status}`);
                this.showAlert(payload.message || 'All notifications marked read.', 'success');
                await this.loadNotifications();
            } catch (err) {
                this.showAlert(`Failed to mark all read: ${err.message}`, 'danger');
            }
        }

        async loadPreferences() {
            try {
                const resp = await fetch(`${this.apiBase}/notifications/preferences`, {
                    headers: authHeaders(),
                    credentials: 'include'
                });
                const payload = await resp.json();
                if (!resp.ok || !payload.data) return;
                const p = payload.data;
                const langSel = document.getElementById('selNotifLanguage');
                const chkInApp = document.getElementById('chkChannelInApp');
                const chkSms = document.getElementById('chkChannelSms');
                const chkWa = document.getElementById('chkChannelWhatsapp');

                if (langSel && p.preferred_language) langSel.value = p.preferred_language;
                if (chkInApp) chkInApp.checked = Boolean(p.in_app_enabled);
                if (chkSms) chkSms.checked = Boolean(p.sms_sim_enabled);
                if (chkWa) chkWa.checked = Boolean(p.whatsapp_sim_enabled);
            } catch (err) {
                this.showAlert(`Failed to load preferences: ${err.message}`, 'warning');
            }
        }

        async savePreferences() {
            const preferred_language = document.getElementById('selNotifLanguage')?.value || 'en';
            const in_app_enabled = Boolean(document.getElementById('chkChannelInApp')?.checked);
            const sms_sim_enabled = Boolean(document.getElementById('chkChannelSms')?.checked);
            const whatsapp_sim_enabled = Boolean(document.getElementById('chkChannelWhatsapp')?.checked);

            try {
                const resp = await fetch(`${this.apiBase}/notifications/preferences`, {
                    method: 'PUT',
                    headers: authHeaders(),
                    credentials: 'include',
                    body: JSON.stringify({
                        preferred_language,
                        in_app_enabled,
                        sms_sim_enabled,
                        whatsapp_sim_enabled
                    })
                });
                const payload = await resp.json();
                if (!resp.ok) throw new Error(payload.message || `HTTP ${resp.status}`);
                this.showAlert('Notification preferences updated successfully.', 'success');
            } catch (err) {
                this.showAlert(`Failed to save preferences: ${err.message}`, 'danger');
            }
        }
    }

    if (typeof document !== 'undefined') {
        document.addEventListener('DOMContentLoaded', () => {
            window.fixConnectNotifications = new NotificationsCenterController();
        });
    }
})();
