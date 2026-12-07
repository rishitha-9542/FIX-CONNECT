"""
FIXCONNECT - Support Desk Domain Package
Omnichannel Customer Support Helpdesk, Triage, SLA Timer, and Escalation Desk.
Keep package root lightweight (no route/blueprint import) so ORM models can load safely
during `backend.models` initialization without circular imports with `auth_middleware`.
"""

from backend.domains.support_desk.models import (
    SupportCannedResponse,
    SupportTicket,
    SupportTicketAuditEvent,
    SupportTicketComment,
)

__all__ = [
    'SupportTicket',
    'SupportTicketComment',
    'SupportCannedResponse',
    'SupportTicketAuditEvent',
]
