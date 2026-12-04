/**
 * FixConnect Admin Support Workbench Controller
 * Connects /admin/support-desk.html to /api/support admin endpoints.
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

    class AdminSupportWorkbenchController {
        constructor() {
            this.apiBase = resolveApiBaseUrl();
            this.tickets = [];
            this.macros = [];
            this.selectedTicketId = null;
        }

        showAlert(message, type = 'info') {
            const box = document.getElementById('adminSupportAlert');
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

        async loadOverview() {
            const metrics = await this.requestJson('/support/analytics/overview');
            document.getElementById('kpiTotalTickets').textContent = String(metrics.total_tickets ?? 0);
            document.getElementById('kpiOpenBacklog').textContent = String(metrics.open_backlog ?? 0);
            document.getElementById('kpiSlaCompliance').textContent = `${metrics.sla_compliance_pct ?? 100}%`;
            document.getElementById('kpiBreachedCount').textContent = String(metrics.sla_breached_count ?? 0);
            document.getElementById('kpiCsatAvg').textContent = metrics.csat_average != null ? `${metrics.csat_average} / 5` : 'N/A';
        }

        async loadQueue() {
            const queue = document.getElementById('filterQueue')?.value || '';
            const status = document.getElementById('filterStatus')?.value || '';
            const params = new URLSearchParams();
            if (queue) params.set('queue', queue);
            if (status) params.set('status', status);
            const qs = params.toString() ? `?${params.toString()}` : '';
            const data = await this.requestJson(`/support/tickets${qs}`);
            this.tickets = data?.tickets || [];
            this.renderQueue();
        }

        async loadMacros() {
            const data = await this.requestJson('/support/macros');
            this.macros = data?.macros || [];
            const sel = document.getElementById('selMacroList');
            if (!sel) return;
            sel.innerHTML = this.macros.length
                ? this.macros.map((m) => `<option value="${escapeHtml(m.id)}">${escapeHtml(m.macro_code)} — ${escapeHtml(m.title)} (${escapeHtml(m.language)})</option>`).join('')
                : '<option value="">No macros created yet</option>';
        }

        renderQueue() {
            const list = document.getElementById('adminQueueList');
            if (!list) return;
            if (!this.tickets.length) {
                list.innerHTML = '<div class="text-muted small">No tickets match the selected filters.</div>';
                return;
            }
            list.innerHTML = this.tickets.map((t) => `
                <div class="queue-item ${t.id === this.selectedTicketId ? 'active' : ''}" data-ticket-id="${escapeHtml(t.id)}">
                    <div class="d-flex justify-content-between small">
                        <strong>${escapeHtml(t.ticket_number)}</strong>
                        <span>${escapeHtml(t.priority)}${t.sla_breached ? ' (BREACHED)' : ''}</span>
                    </div>
                    <div class="small fw-semibold mt-1">${escapeHtml(t.subject)}</div>
                    <div class="small text-muted">${escapeHtml(t.queue_name)} • ${escapeHtml(t.status)}</div>
                </div>
            `).join('');

            list.querySelectorAll('.queue-item').forEach((item) => {
                item.addEventListener('click', () => {
                    this.selectTicket(Number(item.getAttribute('data-ticket-id')));
                });
            });
        }

        async selectTicket(ticketId) {
            this.selectedTicketId = ticketId;
            this.renderQueue();
            const ticket = await this.requestJson(`/support/tickets/${ticketId}`);
            document.getElementById('adminDetailPlaceholder').style.display = 'none';
            document.getElementById('adminTicketDetail').style.display = 'block';
            document.getElementById('admDetailSubject').textContent = ticket.subject || '';
            document.getElementById('admDetailMeta').textContent =
                `${ticket.ticket_number} | Requester: ${ticket.requester_email || ticket.requester_user_id} | ` +
                `Queue: ${ticket.queue_name} | Status: ${ticket.status} | Agent: ${ticket.assigned_agent_email || 'Unassigned'}`;
            document.getElementById('admDetailBody').textContent = ticket.description || '';

            const comments = ticket.comments || [];
            document.getElementById('admCommentsList').innerHTML = comments.length
                ? comments.map((c) => `
                    <div class="comment-box ${c.is_internal ? 'internal' : ''}">
                        <div class="small fw-bold">${c.is_internal ? '[INTERNAL] ' : ''}${escapeHtml(c.author_role)} (${escapeHtml(c.author_email || 'agent')})</div>
                        <div class="small mt-1">${escapeHtml(c.body)}</div>
                    </div>
                `).join('')
                : '<div class="text-muted small">No comments logged yet.</div>';
        }

        bindEvents() {
            document.getElementById('filterQueue')?.addEventListener('change', () => this.loadQueue().catch((e) => this.showAlert(e.message, 'danger')));
            document.getElementById('filterStatus')?.addEventListener('change', () => this.loadQueue().catch((e) => this.showAlert(e.message, 'danger')));

            document.getElementById('btnRunSlaSweep')?.addEventListener('click', async () => {
                try {
                    const res = await this.requestJson('/support/jobs/check-sla-breaches', { method: 'POST', body: '{}' });
                    this.showAlert(`SLA Sweep: checked ${res.checked_count}, newly breached ${res.newly_breached_count}.`, 'info');
                    await Promise.all([this.loadOverview(), this.loadQueue()]);
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });

            document.getElementById('btnAutoAssign')?.addEventListener('click', async () => {
                if (!this.selectedTicketId) return;
                try {
                    await this.requestJson(`/support/tickets/${this.selectedTicketId}/auto-assign`, { method: 'POST', body: '{}' });
                    await Promise.all([this.selectTicket(this.selectedTicketId), this.loadQueue()]);
                    this.showAlert('Ticket auto-assigned.', 'success');
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });

            document.getElementById('btnEscalateTicket')?.addEventListener('click', async () => {
                if (!this.selectedTicketId) return;
                try {
                    await this.requestJson(`/support/tickets/${this.selectedTicketId}/escalate`, {
                        method: 'POST',
                        body: JSON.stringify({ reason: 'Escalated from admin support workbench' }),
                    });
                    await Promise.all([this.selectTicket(this.selectedTicketId), this.loadQueue(), this.loadOverview()]);
                    this.showAlert('Ticket escalated.', 'warning');
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });

            document.getElementById('btnUpdateStatus')?.addEventListener('click', async () => {
                if (!this.selectedTicketId) return;
                try {
                    await this.requestJson(`/support/tickets/${this.selectedTicketId}/status`, {
                        method: 'PATCH',
                        body: JSON.stringify({
                            status: document.getElementById('selNewStatus').value,
                            note: document.getElementById('txtStatusNote').value,
                        }),
                    });
                    await Promise.all([this.selectTicket(this.selectedTicketId), this.loadQueue(), this.loadOverview()]);
                    this.showAlert('Status updated.', 'success');
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });

            document.getElementById('btnApplyMacro')?.addEventListener('click', async () => {
                if (!this.selectedTicketId) return;
                const macroId = document.getElementById('selMacroList').value;
                if (!macroId) return;
                try {
                    await this.requestJson(`/support/tickets/${this.selectedTicketId}/apply-macro/${macroId}`, {
                        method: 'POST',
                        body: '{}',
                    });
                    await this.selectTicket(this.selectedTicketId);
                    this.showAlert('Macro response posted.', 'success');
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });

            document.getElementById('admReplyForm')?.addEventListener('submit', async (ev) => {
                ev.preventDefault();
                if (!this.selectedTicketId) return;
                try {
                    await this.requestJson(`/support/tickets/${this.selectedTicketId}/comments`, {
                        method: 'POST',
                        body: JSON.stringify({
                            body: document.getElementById('txtAdmReply').value,
                            is_internal: document.getElementById('chkInternalNote').checked,
                        }),
                    });
                    document.getElementById('txtAdmReply').value = '';
                    await this.selectTicket(this.selectedTicketId);
                    this.showAlert('Comment recorded.', 'success');
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });

            document.getElementById('newMacroForm')?.addEventListener('submit', async (ev) => {
                ev.preventDefault();
                try {
                    const created = await this.requestJson('/support/macros', {
                        method: 'POST',
                        body: JSON.stringify({
                            macro_code: document.getElementById('txtMacroCode').value,
                            title: document.getElementById('txtMacroTitle').value,
                            category: document.getElementById('selMacroCategory').value,
                            language: document.getElementById('selMacroLang').value,
                            template_body: document.getElementById('txtMacroBody').value,
                        }),
                    });
                    ev.target.reset();
                    await this.loadMacros();
                    this.showAlert(`Macro ${created.macro_code} saved.`, 'success');
                } catch (err) {
                    this.showAlert(err.message, 'danger');
                }
            });
        }

        async init() {
            this.bindEvents();
            try {
                await Promise.all([this.loadOverview(), this.loadQueue(), this.loadMacros()]);
            } catch (err) {
                this.showAlert(err.message, 'danger');
            }
        }
    }

    if (typeof document !== 'undefined') {
        document.addEventListener('DOMContentLoaded', () => {
            const ctrl = new AdminSupportWorkbenchController();
            ctrl.init();
        });
    }
})();
