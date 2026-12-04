"""
FIXCONNECT - Support Desk Business Service
Orchestrates omnichannel ticket lifecycle, RBAC enforcement, SLA clocks,
canned macros, escalation, and audit logging.
"""

from datetime import datetime, timezone
import json
import re
import uuid

from sqlalchemy import or_

from backend.extensions import db
from backend.models import User
from backend.domains.support_desk.models import (
    SupportCannedResponse,
    SupportTicket,
    SupportTicketAuditEvent,
    SupportTicketComment,
)
from backend.domains.support_desk.sla_timer import (
    SLA_POLICIES,
    add_sla_seconds,
    calculate_sla_deadlines,
    is_ticket_sla_breached,
    pause_resolution_clock,
    resume_resolution_clock,
)
from backend.domains.support_desk.triage_engine import classify_ticket, select_balanced_agent
from backend.domains.support_desk.validators import (
    SupportNotFoundError,
    SupportPermissionError,
    SupportStateError,
    SupportValidationError,
    sanitize_attachments,
    validate_booking_id,
    validate_category,
    validate_channel,
    validate_comment_body,
    validate_csat,
    validate_macro_payload,
    validate_priority,
    validate_reopen,
    validate_status_transition,
    validate_subject_description,
    validate_tags,
)

_TEMPLATE_VAR_RE = re.compile(r'\{\{\s*([a-zA-Z0-9_]+)\s*\}\}')


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _generate_ticket_number(now: datetime) -> str:
    return f"SUP-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


def _get_ticket_or_404(ticket_id: int) -> SupportTicket:
    ticket = db.session.get(SupportTicket, ticket_id)
    if not ticket:
        raise SupportNotFoundError(f"Support ticket {ticket_id} not found.")
    return ticket


def _ensure_ticket_access(ticket: SupportTicket, current_user: User) -> None:
    if current_user.role == 'ADMIN':
        return
    if ticket.requester_user_id != current_user.id:
        raise SupportPermissionError("You are not authorized to access this support ticket.")


def _log_audit(
    ticket_id: int,
    event_type: str,
    old_value: str | None,
    new_value: str | None,
    actor_user_id: int | None,
    created_at: datetime | None = None,
) -> None:
    db.session.add(
        SupportTicketAuditEvent(
            ticket_id=ticket_id,
            event_type=event_type,
            old_value=old_value,
            new_value=new_value,
            actor_user_id=actor_user_id,
            created_at=created_at or _utcnow(),
        )
    )


class SupportDeskService:
    """Core transactional operations for FixConnect Support Desk."""

    @staticmethod
    def create_ticket(requester_user: User, payload: dict) -> dict:
        if not isinstance(payload, dict):
            raise SupportValidationError("Invalid request payload.")

        if requester_user.role in ('CUSTOMER', 'TECHNICIAN'):
            requester_role = requester_user.role
        elif requester_user.role == 'ADMIN':
            raw_role = str(payload.get('requester_role') or 'CUSTOMER').strip().upper()
            if raw_role not in ('CUSTOMER', 'TECHNICIAN'):
                raise SupportValidationError("requester_role must be CUSTOMER or TECHNICIAN.")
            requester_role = raw_role
        else:
            raise SupportPermissionError("Unsupported user role for creating support tickets.")

        channel = validate_channel(payload.get('channel'))
        req_category = validate_category(payload.get('category'))
        req_priority = validate_priority(payload.get('priority'))
        subject, description = validate_subject_description(
            payload.get('subject'),
            payload.get('description'),
        )
        booking_id = validate_booking_id(payload.get('booking_id'))
        tags = validate_tags(payload.get('tags'))
        attachments = sanitize_attachments(payload.get('attachments'))

        triage = classify_ticket(
            subject=subject,
            description=description,
            requested_category=req_category,
            requested_priority=req_priority,
            existing_tags=tags,
        )

        now = _utcnow()
        first_due, resolution_due = calculate_sla_deadlines(now, triage.priority)

        ticket = SupportTicket(
            ticket_number=_generate_ticket_number(now),
            requester_user_id=requester_user.id,
            requester_role=requester_role,
            booking_id=booking_id,
            channel=channel,
            category=triage.category,
            queue_name=triage.queue_name,
            priority=triage.priority,
            subject=subject,
            description=description,
            status='OPEN',
            first_response_due_at=first_due,
            resolution_due_at=resolution_due,
            sla_breached=False,
            reopen_count=0,
            tags_json=json.dumps(triage.tags),
            created_at=now,
            updated_at=now,
        )
        db.session.add(ticket)
        db.session.flush()

        if attachments:
            db.session.add(
                SupportTicketComment(
                    ticket_id=ticket.id,
                    author_user_id=requester_user.id,
                    author_role=requester_user.role,
                    is_internal=False,
                    body='Initial ticket attachments uploaded.',
                    attachment_meta_json=json.dumps(attachments),
                    created_at=now,
                )
            )

        _log_audit(
            ticket_id=ticket.id,
            event_type='TICKET_CREATED',
            old_value=None,
            new_value=f"status=OPEN;queue={triage.queue_name};priority={triage.priority}",
            actor_user_id=requester_user.id,
            created_at=now,
        )
        db.session.commit()

        result = ticket.to_dict(include_comments=bool(attachments), include_internal=False)
        result['triage_meta'] = {
            'severity_score': triage.severity_score,
            'matched_rules': triage.matched_rules,
        }
        return result

    @staticmethod
    def list_my_tickets(requester_user: User, status_filter: str | None = None) -> list[dict]:
        query = SupportTicket.query.filter_by(requester_user_id=requester_user.id)
        if status_filter:
            query = query.filter_by(status=status_filter.strip().upper())
        tickets = query.order_by(SupportTicket.created_at.desc()).all()
        return [t.to_dict(include_comments=False, include_internal=False) for t in tickets]

    @staticmethod
    def list_all_tickets(filters: dict | None = None) -> list[dict]:
        filters = filters or {}
        query = SupportTicket.query

        status = (filters.get('status') or '').strip().upper()
        if status:
            query = query.filter_by(status=status)

        queue_name = (filters.get('queue') or filters.get('queue_name') or '').strip().upper()
        if queue_name:
            query = query.filter_by(queue_name=queue_name)

        priority = (filters.get('priority') or '').strip().upper()
        if priority:
            query = query.filter_by(priority=priority)

        category = (filters.get('category') or '').strip().upper()
        if category:
            query = query.filter_by(category=category)

        sla_breached_raw = filters.get('sla_breached')
        if sla_breached_raw is not None and str(sla_breached_raw).strip() != '':
            val = str(sla_breached_raw).strip().lower()
            if val in ('true', '1', 'yes'):
                query = query.filter(SupportTicket.sla_breached.is_(True))
            elif val in ('false', '0', 'no'):
                query = query.filter(SupportTicket.sla_breached.is_(False))

        search = (filters.get('search') or '').strip()
        if search:
            pattern = f"%{search}%"
            query = query.filter(
                or_(
                    SupportTicket.ticket_number.ilike(pattern),
                    SupportTicket.subject.ilike(pattern),
                    SupportTicket.booking_id.ilike(pattern),
                )
            )

        tickets = query.order_by(SupportTicket.created_at.desc()).all()
        return [t.to_dict(include_comments=False, include_internal=False) for t in tickets]

    @staticmethod
    def get_ticket_detail(ticket_id: int, current_user: User) -> dict:
        ticket = _get_ticket_or_404(ticket_id)
        _ensure_ticket_access(ticket, current_user)
        is_admin = current_user.role == 'ADMIN'
        return ticket.to_dict(
            include_comments=True,
            include_internal=is_admin,
            include_audit=is_admin,
        )

    @staticmethod
    def add_comment(ticket_id: int, current_user: User, payload: dict) -> dict:
        if not isinstance(payload, dict):
            raise SupportValidationError("Invalid request payload.")

        ticket = _get_ticket_or_404(ticket_id)
        _ensure_ticket_access(ticket, current_user)

        is_internal = bool(payload.get('is_internal', False))
        if is_internal and current_user.role != 'ADMIN':
            raise SupportPermissionError("Only support admins may post internal notes.")

        body = validate_comment_body(payload.get('body'))
        attachments = sanitize_attachments(payload.get('attachments'))
        now = _utcnow()

        comment = SupportTicketComment(
            ticket_id=ticket.id,
            author_user_id=current_user.id,
            author_role=current_user.role,
            is_internal=is_internal,
            body=body,
            attachment_meta_json=json.dumps(attachments),
            created_at=now,
        )
        db.session.add(comment)

        if current_user.role == 'ADMIN' and not is_internal and ticket.first_responded_at is None:
            ticket.first_responded_at = now
            if ticket.first_response_due_at and now > ticket.first_response_due_at:
                ticket.sla_breached = True

        # If requester replies while waiting on customer, automatically resume SLA clock and move to IN_PROGRESS
        if current_user.role != 'ADMIN' and ticket.status == 'WAITING_ON_CUSTOMER':
            paused_secs = resume_resolution_clock(ticket, now=now)
            old_status = ticket.status
            ticket.status = 'IN_PROGRESS'
            _log_audit(
                ticket_id=ticket.id,
                event_type='STATUS_CHANGED',
                old_value=old_status,
                new_value=f"IN_PROGRESS (customer replied; paused_sla_seconds={paused_secs})",
                actor_user_id=current_user.id,
                created_at=now,
            )

        _log_audit(
            ticket_id=ticket.id,
            event_type='INTERNAL_NOTE_ADDED' if is_internal else 'COMMENT_ADDED',
            old_value=None,
            new_value=f"author_role={current_user.role};attachments={len(attachments)}",
            actor_user_id=current_user.id,
            created_at=now,
        )
        ticket.updated_at = now
        db.session.commit()
        return comment.to_dict()

    @staticmethod
    def assign_ticket(ticket_id: int, admin_user: User, agent_user_id: int | None) -> dict:
        ticket = _get_ticket_or_404(ticket_id)
        if agent_user_id is None:
            raise SupportValidationError("agent_user_id is required.")

        try:
            target_id = int(agent_user_id)
        except (TypeError, ValueError) as exc:
            raise SupportValidationError("agent_user_id must be an integer.") from exc

        agent = db.session.get(User, target_id)
        if not agent or agent.role != 'ADMIN' or agent.status != 'ACTIVE':
            raise SupportValidationError("Assigned agent must be an ACTIVE ADMIN user.")

        now = _utcnow()
        old_agent = str(ticket.assigned_agent_user_id) if ticket.assigned_agent_user_id else None
        ticket.assigned_agent_user_id = agent.id

        if ticket.status == 'OPEN':
            ticket.status = 'TRIAGED'
            _log_audit(
                ticket_id=ticket.id,
                event_type='STATUS_CHANGED',
                old_value='OPEN',
                new_value='TRIAGED',
                actor_user_id=admin_user.id,
                created_at=now,
            )

        _log_audit(
            ticket_id=ticket.id,
            event_type='AGENT_ASSIGNED',
            old_value=old_agent,
            new_value=str(agent.id),
            actor_user_id=admin_user.id,
            created_at=now,
        )
        ticket.updated_at = now
        db.session.commit()
        return ticket.to_dict(include_comments=True, include_internal=True, include_audit=True)

    @staticmethod
    def auto_assign_ticket(ticket_id: int, admin_user: User, candidate_agent_ids: list[int] | None = None) -> dict:
        agent = select_balanced_agent(candidate_agent_ids=candidate_agent_ids)
        if not agent:
            raise SupportStateError("No active support admin agents available for auto-assignment.")
        return SupportDeskService.assign_ticket(ticket_id, admin_user, agent.id)

    @staticmethod
    def update_status(ticket_id: int, admin_user: User, new_status: str, note: str | None = None) -> dict:
        ticket = _get_ticket_or_404(ticket_id)
        old_status = ticket.status
        target_status = validate_status_transition(old_status, new_status)
        now = _utcnow()

        if old_status == 'WAITING_ON_CUSTOMER' and target_status != 'WAITING_ON_CUSTOMER':
            resume_resolution_clock(ticket, now=now)

        if target_status == 'WAITING_ON_CUSTOMER':
            pause_resolution_clock(ticket, now=now)

        if target_status in ('RESOLVED', 'CLOSED'):
            if ticket.resolved_at is None:
                ticket.resolved_at = now
            if ticket.first_responded_at is None:
                ticket.first_responded_at = now
            if is_ticket_sla_breached(ticket, now=now):
                ticket.sla_breached = True

        ticket.status = target_status
        ticket.updated_at = now

        _log_audit(
            ticket_id=ticket.id,
            event_type='STATUS_CHANGED',
            old_value=old_status,
            new_value=target_status,
            actor_user_id=admin_user.id,
            created_at=now,
        )

        if note and str(note).strip():
            db.session.add(
                SupportTicketComment(
                    ticket_id=ticket.id,
                    author_user_id=admin_user.id,
                    author_role=admin_user.role,
                    is_internal=True,
                    body=str(note).strip()[:5000],
                    attachment_meta_json='[]',
                    created_at=now,
                )
            )

        db.session.commit()
        return ticket.to_dict(include_comments=True, include_internal=True, include_audit=True)

    @staticmethod
    def escalate_ticket(
        ticket_id: int,
        admin_user: User,
        reason: str | None = None,
        target_queue: str | None = None,
    ) -> dict:
        ticket = _get_ticket_or_404(ticket_id)
        if ticket.status == 'CLOSED':
            raise SupportStateError("Closed tickets cannot be escalated; reopen first.")

        now = _utcnow()
        if ticket.status == 'WAITING_ON_CUSTOMER':
            resume_resolution_clock(ticket, now=now)

        old_state = f"status={ticket.status};priority={ticket.priority};queue={ticket.queue_name}"
        ticket.status = 'ESCALATED'
        ticket.priority = 'URGENT'
        ticket.queue_name = (target_queue or 'ESCALATIONS_L2').strip().upper()[:40]
        ticket.updated_at = now

        _log_audit(
            ticket_id=ticket.id,
            event_type='TICKET_ESCALATED',
            old_value=old_state,
            new_value=f"status=ESCALATED;priority=URGENT;queue={ticket.queue_name}",
            actor_user_id=admin_user.id,
            created_at=now,
        )

        clean_reason = (reason or '').strip()
        if clean_reason:
            db.session.add(
                SupportTicketComment(
                    ticket_id=ticket.id,
                    author_user_id=admin_user.id,
                    author_role=admin_user.role,
                    is_internal=True,
                    body=f"[Escalation Note] {clean_reason[:4800]}",
                    attachment_meta_json='[]',
                    created_at=now,
                )
            )

        db.session.commit()
        return ticket.to_dict(include_comments=True, include_internal=True, include_audit=True)

    @staticmethod
    def reopen_ticket(ticket_id: int, current_user: User, reason: str | None = None) -> dict:
        ticket = _get_ticket_or_404(ticket_id)
        _ensure_ticket_access(ticket, current_user)

        now = _utcnow()
        validate_reopen(ticket, now=now)

        old_status = ticket.status
        ticket.status = 'REOPENED'
        ticket.reopen_count = (ticket.reopen_count or 0) + 1
        ticket.resolved_at = None
        ticket.sla_paused_at = None

        policy = SLA_POLICIES.get(ticket.priority, SLA_POLICIES['MEDIUM'])
        ticket.resolution_due_at = add_sla_seconds(now, policy['resolution_seconds'], ticket.priority)
        ticket.updated_at = now

        _log_audit(
            ticket_id=ticket.id,
            event_type='TICKET_REOPENED',
            old_value=old_status,
            new_value=f"REOPENED (count={ticket.reopen_count})",
            actor_user_id=current_user.id,
            created_at=now,
        )

        clean_reason = (reason or '').strip()
        if clean_reason:
            db.session.add(
                SupportTicketComment(
                    ticket_id=ticket.id,
                    author_user_id=current_user.id,
                    author_role=current_user.role,
                    is_internal=False,
                    body=clean_reason[:5000],
                    attachment_meta_json='[]',
                    created_at=now,
                )
            )

        db.session.commit()
        is_admin = current_user.role == 'ADMIN'
        return ticket.to_dict(include_comments=True, include_internal=is_admin, include_audit=is_admin)

    @staticmethod
    def submit_csat(ticket_id: int, current_user: User, score, feedback: str | None = None) -> dict:
        ticket = _get_ticket_or_404(ticket_id)
        _ensure_ticket_access(ticket, current_user)

        numeric_score, clean_feedback = validate_csat(ticket, score, feedback)
        now = _utcnow()

        ticket.csat_score = numeric_score
        ticket.csat_feedback = clean_feedback
        ticket.updated_at = now

        _log_audit(
            ticket_id=ticket.id,
            event_type='CSAT_SUBMITTED',
            old_value=None,
            new_value=str(numeric_score),
            actor_user_id=current_user.id,
            created_at=now,
        )
        db.session.commit()
        is_admin = current_user.role == 'ADMIN'
        return ticket.to_dict(include_comments=False, include_internal=is_admin)

    @staticmethod
    def list_macros(category: str | None = None, language: str | None = None, active_only: bool = True) -> list[dict]:
        query = SupportCannedResponse.query
        if active_only:
            query = query.filter_by(is_active=True)
        if category:
            query = query.filter_by(category=category.strip().upper())
        if language:
            query = query.filter_by(language=language.strip().lower())
        macros = query.order_by(SupportCannedResponse.usage_count.desc(), SupportCannedResponse.id.asc()).all()
        return [m.to_dict() for m in macros]

    @staticmethod
    def create_macro(admin_user: User, payload: dict) -> dict:
        clean = validate_macro_payload(payload)
        existing = SupportCannedResponse.query.filter_by(macro_code=clean['macro_code']).first()
        if existing:
            raise SupportStateError(f"Macro code '{clean['macro_code']}' already exists.")

        macro = SupportCannedResponse(
            macro_code=clean['macro_code'],
            title=clean['title'],
            category=clean['category'],
            language=clean['language'],
            template_body=clean['template_body'],
            is_active=clean['is_active'],
            created_by_user_id=admin_user.id,
        )
        db.session.add(macro)
        db.session.commit()
        return macro.to_dict()

    @staticmethod
    def apply_macro_to_ticket(
        ticket_id: int,
        macro_id: int,
        admin_user: User,
        variables: dict | None = None,
        is_internal: bool = False,
    ) -> dict:
        ticket = _get_ticket_or_404(ticket_id)
        macro = db.session.get(SupportCannedResponse, macro_id)
        if not macro or not macro.is_active:
            raise SupportNotFoundError(f"Active canned macro {macro_id} not found.")

        context = {
            'ticket_number': ticket.ticket_number,
            'booking_id': ticket.booking_id or 'N/A',
            'category': ticket.category,
            'priority': ticket.priority,
            'requester_email': ticket.requester.email if ticket.requester else 'Customer',
        }
        if isinstance(variables, dict):
            for k, v in variables.items():
                if isinstance(k, str) and v is not None:
                    context[k] = str(v)

        rendered_body = _TEMPLATE_VAR_RE.sub(
            lambda m: context.get(m.group(1), m.group(0)),
            macro.template_body,
        )

        now = _utcnow()
        comment = SupportTicketComment(
            ticket_id=ticket.id,
            author_user_id=admin_user.id,
            author_role=admin_user.role,
            is_internal=bool(is_internal),
            body=rendered_body,
            attachment_meta_json='[]',
            created_at=now,
        )
        db.session.add(comment)

        macro.usage_count = (macro.usage_count or 0) + 1
        if not is_internal and ticket.first_responded_at is None:
            ticket.first_responded_at = now
            if ticket.first_response_due_at and now > ticket.first_response_due_at:
                ticket.sla_breached = True

        _log_audit(
            ticket_id=ticket.id,
            event_type='MACRO_APPLIED',
            old_value=None,
            new_value=macro.macro_code,
            actor_user_id=admin_user.id,
            created_at=now,
        )
        ticket.updated_at = now
        db.session.commit()

        return {
            'comment': comment.to_dict(),
            'macro': macro.to_dict(),
            'ticket_id': ticket.id,
        }
