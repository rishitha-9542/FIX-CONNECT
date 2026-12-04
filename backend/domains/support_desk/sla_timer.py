"""
FIXCONNECT - Support Desk SLA Timer Engine
Calculates First Response & Resolution deadlines (24x7 for HIGH/URGENT,
Mon-Sat 09:00-20:00 business hours for LOW/MEDIUM), handles WAITING_ON_CUSTOMER
clock pauses, and detects SLA breaches.
"""

from datetime import datetime, time, timedelta, timezone

from backend.extensions import db
from backend.domains.support_desk.models import SupportTicket, SupportTicketAuditEvent

BUSINESS_START = time(9, 0, 0)
BUSINESS_END = time(20, 0, 0)
BUSINESS_WEEKDAYS = frozenset({0, 1, 2, 3, 4, 5})  # Mon (0) through Sat (5); Sun (6) closed

SLA_POLICIES = {
    'URGENT': {'first_response_seconds': 15 * 60, 'resolution_seconds': 4 * 3600, 'mode': '24x7'},
    'HIGH': {'first_response_seconds': 1 * 3600, 'resolution_seconds': 12 * 3600, 'mode': '24x7'},
    'MEDIUM': {'first_response_seconds': 4 * 3600, 'resolution_seconds': 24 * 3600, 'mode': 'business_hours'},
    'LOW': {'first_response_seconds': 8 * 3600, 'resolution_seconds': 48 * 3600, 'mode': 'business_hours'},
}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def is_24x7_priority(priority: str) -> bool:
    return SLA_POLICIES.get(priority, SLA_POLICIES['MEDIUM'])['mode'] == '24x7'


def _align_to_business_start(dt: datetime) -> datetime:
    """Advances dt forward to the next open business-hours instant if currently outside."""
    cursor = dt
    while True:
        if cursor.weekday() not in BUSINESS_WEEKDAYS:
            next_day = cursor.date() + timedelta(days=1)
            cursor = datetime.combine(next_day, BUSINESS_START)
            continue

        day_start = datetime.combine(cursor.date(), BUSINESS_START)
        day_end = datetime.combine(cursor.date(), BUSINESS_END)
        if cursor < day_start:
            return day_start
        if cursor >= day_end:
            next_day = cursor.date() + timedelta(days=1)
            cursor = datetime.combine(next_day, BUSINESS_START)
            continue
        return cursor


def add_business_seconds(start_dt: datetime, seconds: int) -> datetime:
    """Adds active seconds only during Mon-Sat 09:00-20:00."""
    if seconds <= 0:
        return start_dt
    remaining = int(seconds)
    cursor = _align_to_business_start(start_dt)

    while remaining > 0:
        day_end = datetime.combine(cursor.date(), BUSINESS_END)
        available = int((day_end - cursor).total_seconds())
        if available <= 0:
            next_day = cursor.date() + timedelta(days=1)
            cursor = _align_to_business_start(datetime.combine(next_day, BUSINESS_START))
            continue

        if remaining <= available:
            return cursor + timedelta(seconds=remaining)

        remaining -= available
        next_day = cursor.date() + timedelta(days=1)
        cursor = _align_to_business_start(datetime.combine(next_day, BUSINESS_START))

    return cursor


def elapsed_business_seconds(start_dt: datetime, end_dt: datetime) -> int:
    """Computes total business-hours seconds between start_dt and end_dt."""
    if end_dt <= start_dt:
        return 0

    total = 0
    cursor = _align_to_business_start(start_dt)
    while cursor < end_dt:
        day_end = datetime.combine(cursor.date(), BUSINESS_END)
        segment_end = min(end_dt, day_end)
        if segment_end > cursor:
            total += int((segment_end - cursor).total_seconds())
        next_day = cursor.date() + timedelta(days=1)
        cursor = _align_to_business_start(datetime.combine(next_day, BUSINESS_START))
    return total


def add_sla_seconds(start_dt: datetime, seconds: int, priority: str) -> datetime:
    if seconds <= 0:
        return start_dt
    if is_24x7_priority(priority):
        return start_dt + timedelta(seconds=int(seconds))
    return add_business_seconds(start_dt, int(seconds))


def elapsed_sla_seconds(start_dt: datetime, end_dt: datetime, priority: str) -> int:
    if end_dt <= start_dt:
        return 0
    if is_24x7_priority(priority):
        return int((end_dt - start_dt).total_seconds())
    return elapsed_business_seconds(start_dt, end_dt)


def calculate_sla_deadlines(created_at: datetime, priority: str) -> tuple[datetime, datetime]:
    policy = SLA_POLICIES.get(priority, SLA_POLICIES['MEDIUM'])
    first_due = add_sla_seconds(created_at, policy['first_response_seconds'], priority)
    resolution_due = add_sla_seconds(created_at, policy['resolution_seconds'], priority)
    return first_due, resolution_due


def pause_resolution_clock(ticket: SupportTicket, now: datetime | None = None) -> None:
    """Marks the resolution SLA clock as paused when entering WAITING_ON_CUSTOMER."""
    current_time = now or _utcnow()
    if ticket.sla_paused_at is None:
        ticket.sla_paused_at = current_time


def resume_resolution_clock(ticket: SupportTicket, now: datetime | None = None) -> int:
    """
    Resumes a paused resolution SLA clock when leaving WAITING_ON_CUSTOMER,
    pushing resolution_due_at forward by the elapsed SLA duration while paused.
    Returns paused SLA seconds applied.
    """
    current_time = now or _utcnow()
    if ticket.sla_paused_at is None:
        return 0
    paused_sla_secs = elapsed_sla_seconds(ticket.sla_paused_at, current_time, ticket.priority)
    if paused_sla_secs > 0 and ticket.resolution_due_at is not None:
        ticket.resolution_due_at = add_sla_seconds(ticket.resolution_due_at, paused_sla_secs, ticket.priority)
        ticket.sla_paused_seconds = (ticket.sla_paused_seconds or 0) + paused_sla_secs
    ticket.sla_paused_at = None
    return paused_sla_secs


def is_ticket_sla_breached(ticket: SupportTicket, now: datetime | None = None) -> bool:
    """
    Evaluates whether a ticket has breached either First Response or Resolution SLA.
    Automatically ignores the resolution clock while status == 'WAITING_ON_CUSTOMER'.
    """
    if ticket.sla_breached:
        return True

    current_time = now or _utcnow()

    # Check First Response SLA
    if ticket.first_responded_at is not None:
        if ticket.first_response_due_at and ticket.first_responded_at > ticket.first_response_due_at:
            return True
    elif ticket.first_response_due_at and current_time > ticket.first_response_due_at:
        return True

    # Check Resolution SLA (paused while waiting on customer)
    if ticket.status in ('RESOLVED', 'CLOSED'):
        if ticket.resolved_at and ticket.resolution_due_at and ticket.resolved_at > ticket.resolution_due_at:
            return True
        return False

    if ticket.status == 'WAITING_ON_CUSTOMER':
        return False

    if ticket.resolution_due_at and current_time > ticket.resolution_due_at:
        return True

    return False


def check_and_mark_sla_breaches(now: datetime | None = None, actor_user_id: int | None = None) -> dict:
    """Scans open/active tickets, flags SLA breaches, and writes audit events."""
    current_time = now or _utcnow()
    active_tickets = SupportTicket.query.filter(
        SupportTicket.status.notin_(('RESOLVED', 'CLOSED')),
        SupportTicket.sla_breached.is_(False),
    ).all()

    breached_ids: list[int] = []
    for ticket in active_tickets:
        if is_ticket_sla_breached(ticket, now=current_time):
            ticket.sla_breached = True
            breached_ids.append(ticket.id)
            db.session.add(SupportTicketAuditEvent(
                ticket_id=ticket.id,
                event_type='SLA_BREACHED',
                old_value='false',
                new_value='true',
                actor_user_id=actor_user_id,
                created_at=current_time,
            ))

    if breached_ids:
        db.session.commit()

    return {
        'checked_count': len(active_tickets),
        'newly_breached_count': len(breached_ids),
        'breached_ticket_ids': breached_ids,
        'checked_at': current_time.isoformat(),
    }
