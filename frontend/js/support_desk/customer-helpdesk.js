/**
 * FixConnect Customer Helpdesk Portal Controller
 * Connects /customer/helpdesk.html to /api/support requester endpoints.
 */
(function () {
    'use strict';

    function resolveApiBaseUrl() {
        if (typeof window === 'undefined') return 'http://127.0.0.1:5000/api';
        const origin = window.location.origin;
        if (!origin || origin === 'null' || window.location.protocol === 'file:') {
            return 'http://127.0.0.1:5000/api';
        }
        return `${origin}/api`;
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
        const token = typeof sessionStorage !== 'undefined'
            ? sessionStorage.getItem('fixconnect_access_token')
            : null;
        return {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
        };
    }

    class CustomerHelpdeskController {
        constructor() {
            this.apiBase = resolveApiBaseUrl();
            this.tickets = [];
            this.selectedTicketId = null;
        }

        showAlert(message, type = 'info') {
            const box = document.getElementById('helpdeskAlert');
            if (!box) return;
            box.className = `alert alert-${type} mb-3`;
            box.textContent = message;
            box.style.display = 'block';
        }

        async requestJson(path, options = {}) {
            const resp = await fetch(`${this.apiBase}${path}`, {
                ...options,
                headers: { ...authHeaders(), ...(options.headers || {}) },
            });
            const payload = await resp.json().catch(() => ({}));
            if (!resp.ok || payload.success === false) {
                throw new Error(payload.message || `Request failed (${resp.status})`);
            }
            return payload.data;
        }

        async loadTickets() {
            const status = document.getElementById('selFilterStatus')?.value || '';
            const qs = status ? `?status=${encodeURIComponent(status)}` : '';
            const data = await this.requestJson(`/support/tickets/my${qs}`);
            this.tickets = data?.tickets || [];
            this.renderTicketList();
        }

        renderTicketList() {
            const container = document.getElementById('myTicketList');
            if (!container) return;
            if (!this.tickets.length) {
                container.innerHTML = '<div class="text-muted small">No tickets found for this filter.</div>';
                return;
            }
            container.innerHTML = this.tickets.map((t) => {
                const activeCls = t.id === this.selectedTicketId ? 'active' : '';
                return `
                    <div class="ticket-row ${activeCls}" data-ticket-id="${escapeHtml(t.id)}">
                        <div class="d-flex justify-content-between align-items-center">
                            <strong class="small">${escapeHtml(t.ticket_number)}</strong>
                            <span class="badge-pill ${t.priority === 'URGENT' ? 'badge-urgent' : ''}">${escapeHtml(t.priority)}</span>
                        </div>
                        <div class="fw-semibold small mt-1">${escapeHtml(t.subject)}</div>
                        <div class="text-muted small mt-1">${escapeHtml(t.queue_name)} • ${escapeHtml(t.status)}</div>
                    </div>
                `;
            }).join('');

            container.querySelectorAll('.ticket-row').forEach((row) => {
                row.addEventListener('click', () => {
                    const id = Number(row.getAttribute('data-ticket-id'));
                    this.selectTicket(id);
                });
            });
        }

        async selectTicket(ticketId) {
            this.selectedTicketId = ticketId;
            this.renderTicketList();
            const ticket = await this.requestJson(`/support/tickets/${ticketId}`);
            this.renderTicketDetail(ticket);
        }

        renderTicketDetail(ticket) {
            document.getElementById('ticketDetailEmpty').style.display = 'none';
            document.getElementById('ticketDetailPane').style.display = 'block';
            document.getElementById('detailSubject').textContent = ticket.subject || '';
            document.getElementById('detailMeta').textContent =
                `${ticket.ticket_number} | Channel: ${ticket.channel} | Queue: ${ticket.queue_name}` +
                (ticket.booking_id ? ` | Booking: ${ticket.booking_id}` : '');

            const pBadge = document.getElementById('detailPriorityBadge');
            pBadge.textContent = ticket.priority;
            pBadge.className = `badge-pill ${ticket.priority === 'URGENT' ? 'badge-urgent' : ''}`;

            const sBadge = document.getElementById('detailStatusBadge');
            sBadge.textContent = ticket.status;
            sBadge.className = `badge-pill ${(ticket.status === 'RESOLVED' || ticket.status === 'CLOSED') ? 'badge-resolved' : ''}`;

            document.getElementById('detailDescription').textContent = ticket.description || '';
            document.getElementById('detailSlaSummary').textContent =
                `First Response Due: ${ticket.first_response_due_at || 'N/A'} | Resolution Due: ${ticket.resolution_due_at || 'N/A'}`;

            const commentsEl = document.getElementById('detailComments');
            const comments = ticket.comments || [];
            commentsEl.innerHTML = comments.length
                ? comments.map((c) => `
                    <div class="comment-item">
                        <div class="small fw-bold">${escapeHtml(c.author_role)} (${escapeHtml(c.author_email || 'user')}) • ${escapeHtml(c.created_at)}</div>
                        <div class="small mt-1">${escapeHtml(c.body)}</div>
                    </div>
                `).join('')
                : '<div class="text-muted small">No replies yet.</div>';

            const canReopen = (ticket.status === 'RESOLVED' || ticket.status === 'CLOSED');
            const btnReopen = document.getElementById('btnReopenTicket');
            btnReopen.style.display = canReopen ? 'inline-block' : 'none';

            const csatPanel = document.getElementById('csatPanel');
            csatPanel.style.display = (canReopen && ticket.csat_score == null) ? 'block' : 'none';
        }

        bindEvents() {
            document.getElementById('selFilterStatus')?.addEventListener('change', () => {
                this.loadTickets().catch((err) => this.showAlert(err.message, 'danger'));
            });

            document.getElementById('newTicketForm')?.addEventListener('submit', async (ev) => {
                ev.preventDefault();
                try {
                    const created = await this.requestJson('/support/tickets', {
                        method: 'POST',
                        body: JSON.stringify({
                            subject: document.getElementById('txtSubject').value,
                            category: document.getElementById('selCategory').value,
                            channel: document.getElementById('selChannel').value,
                            priority: document.getElementById('selPriority').value,
                            booking_id: document.getElementById('txtBookingId').value || null,
                            description: document.getElementById('txtDescription').value,
                        }),
                    });
                    ev.target.reset();
                    this.showAlert(`Ticket ${created.ticket_number} created and routed to ${created.queue_name}.`, 'success');
                    await this.loadTickets();
                    await this.selectTicket(created.id);
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });

            document.getElementById('replyForm')?.addEventListener('submit', async (ev) => {
                ev.preventDefault();
                if (!this.selectedTicketId) return;
                try {
                    await this.requestJson(`/support/tickets/${this.selectedTicketId}/comments`, {
                        method: 'POST',
                        body: JSON.stringify({
                            body: document.getElementById('txtReplyBody').value,
                        }),
                    });
                    document.getElementById('txtReplyBody').value = '';
                    await this.selectTicket(this.selectedTicketId);
                    this.showAlert('Reply posted.', 'success');
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });

            document.getElementById('btnReopenTicket')?.addEventListener('click', async () => {
                if (!this.selectedTicketId) return;
                try {
                    await this.requestJson(`/support/tickets/${this.selectedTicketId}/reopen`, {
                        method: 'POST',
                        body: JSON.stringify({ reason: 'Issue reoccurred after resolution.' }),
                    });
                    await this.loadTickets();
                    await this.selectTicket(this.selectedTicketId);
                    this.showAlert('Ticket reopened.', 'warning');
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });

            document.getElementById('csatForm')?.addEventListener('submit', async (ev) => {
                ev.preventDefault();
                if (!this.selectedTicketId) return;
                try {
                    await this.requestJson(`/support/tickets/${this.selectedTicketId}/csat`, {
                        method: 'POST',
                        body: JSON.stringify({
                            score: Number(document.getElementById('selCsatScore').value),
                            feedback: document.getElementById('txtCsatFeedback').value,
                        }),
                    });
                    await this.selectTicket(this.selectedTicketId);
                    this.showAlert('Thank you for rating your support experience.', 'success');
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });
        }

        async init() {
            this.bindEvents();
            try {
                await this.loadTickets();
            } catch (err) {
                this.showAlert(err.message, 'danger');
            }
        }
    }

    if (typeof document !== 'undefined') {
        document.addEventListener('DOMContentLoaded', () => {
            const ctrl = new CustomerHelpdeskController();
            ctrl.init();
        });
    }
})();
