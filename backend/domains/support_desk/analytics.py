"""
FIXCONNECT - Support Desk Analytics & SLA Metrics
Computes median first response time, resolution rate, SLA compliance %, reopen rate,
CSAT distribution, backlog by queue/priority, and agent workload.
"""

from collections import Counter
import statistics

from backend.domains.support_desk.models import (
    SUPPORT_PRIORITIES,
    SUPPORT_STATUSES,
    SupportTicket,
)


def _round2(value: float) -> float:
    return round(float(value), 2)


def get_overview_metrics(queue_name: str | None = None) -> dict:
    """Computes support helpdesk operational metrics across all or a specific queue."""
    query = SupportTicket.query
    if queue_name:
        query = query.filter_by(queue_name=queue_name.strip().upper())

    tickets: list[SupportTicket] = query.all()
    total = len(tickets)

    if total == 0:
        return {
            'total_tickets': 0,
            'open_backlog': 0,
            'resolved_count': 0,
            'closed_count': 0,
            'escalated_count': 0,
            'sla_breached_count': 0,
            'resolution_rate_pct': 0.0,
            'sla_compliance_pct': 100.0,
            'reopen_rate_pct': 0.0,
            'median_first_response_minutes': 0.0,
            'median_resolution_minutes': 0.0,
            'csat_average': None,
            'csat_count': 0,
            'csat_distribution': {'1': 0, '2': 0, '3': 0, '4': 0, '5': 0},
            'backlog_by_queue': {},
            'backlog_by_priority': {p: 0 for p in SUPPORT_PRIORITIES},
            'backlog_by_status': {s: 0 for s in SUPPORT_STATUSES},
            'agent_workload': [],
        }

    closed_statuses = {'RESOLVED', 'CLOSED'}
    open_tickets = [t for t in tickets if t.status not in closed_statuses]
    resolved_or_closed = [t for t in tickets if t.status in closed_statuses]
    resolved_count = sum(1 for t in tickets if t.status == 'RESOLVED')
    closed_count = sum(1 for t in tickets if t.status == 'CLOSED')
    escalated_count = sum(1 for t in tickets if t.status == 'ESCALATED')
    breached_count = sum(1 for t in tickets if t.sla_breached)
    reopened_ever = sum(1 for t in tickets if (t.reopen_count or 0) > 0)

    first_response_mins = [
        max(0.0, (t.first_responded_at - t.created_at).total_seconds() / 60.0)
        for t in tickets
        if t.first_responded_at is not None and t.created_at is not None
    ]
    resolution_mins = [
        max(0.0, (t.resolved_at - t.created_at).total_seconds() / 60.0)
        for t in tickets
        if t.resolved_at is not None and t.created_at is not None
    ]

    csat_scores = [t.csat_score for t in tickets if t.csat_score is not None]
    csat_dist = {str(score): 0 for score in range(1, 6)}
    for score in csat_scores:
        key = str(score)
        if key in csat_dist:
            csat_dist[key] += 1

    queue_counts = Counter(t.queue_name for t in open_tickets)
    priority_counts = {p: 0 for p in SUPPORT_PRIORITIES}
    for t in open_tickets:
        priority_counts[t.priority] = priority_counts.get(t.priority, 0) + 1

    status_counts = {s: 0 for s in SUPPORT_STATUSES}
    for t in tickets:
        status_counts[t.status] = status_counts.get(t.status, 0) + 1

    agent_buckets: dict[int, dict] = {}
    for t in tickets:
        if t.assigned_agent_user_id is None:
            continue
        bucket = agent_buckets.setdefault(
            t.assigned_agent_user_id,
            {
                'agent_user_id': t.assigned_agent_user_id,
                'agent_email': t.assigned_agent.email if t.assigned_agent else None,
                'active_tickets': 0,
                'resolved_tickets': 0,
                'sla_breached_tickets': 0,
            },
        )
        if t.status in closed_statuses:
            bucket['resolved_tickets'] += 1
        else:
            bucket['active_tickets'] += 1
        if t.sla_breached:
            bucket['sla_breached_tickets'] += 1

    return {
        'total_tickets': total,
        'open_backlog': len(open_tickets),
        'resolved_count': resolved_count,
        'closed_count': closed_count,
        'escalated_count': escalated_count,
        'sla_breached_count': breached_count,
        'resolution_rate_pct': _round2((len(resolved_or_closed) / total) * 100.0),
        'sla_compliance_pct': _round2(((total - breached_count) / total) * 100.0),
        'reopen_rate_pct': _round2((reopened_ever / total) * 100.0),
        'median_first_response_minutes': _round2(statistics.median(first_response_mins)) if first_response_mins else 0.0,
        'median_resolution_minutes': _round2(statistics.median(resolution_mins)) if resolution_mins else 0.0,
        'csat_average': _round2(sum(csat_scores) / len(csat_scores)) if csat_scores else None,
        'csat_count': len(csat_scores),
        'csat_distribution': csat_dist,
        'backlog_by_queue': dict(sorted(queue_counts.items())),
        'backlog_by_priority': priority_counts,
        'backlog_by_status': status_counts,
        'agent_workload': sorted(agent_buckets.values(), key=lambda x: (-x['active_tickets'], x['agent_user_id'])),
    }
