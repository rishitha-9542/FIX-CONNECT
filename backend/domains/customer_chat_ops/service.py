"""
FIXCONNECT - Customer Chat Ops Business Service
"""

import uuid

from backend.domains.customer_chat_ops.chat_sanitizer import sanitize_chat_text
from backend.domains.customer_chat_ops.models import (
    BookingChatThread,
    CannedQuickReply,
    ChatSlaEscalation,
    ThreadMessage,
)
from backend.domains.customer_chat_ops.validators import (
    VALID_PRIORITIES,
    VALID_THREAD_STATUSES,
    ChatOpsError,
    validate_canned_reply,
)
from backend.extensions import db


class CustomerChatOpsService:

    @staticmethod
    def get_overview() -> dict:
        threads = BookingChatThread.query.order_by(BookingChatThread.id.desc()).limit(50).all()
        replies = CannedQuickReply.query.order_by(CannedQuickReply.id.desc()).all()
        escalations = ChatSlaEscalation.query.order_by(ChatSlaEscalation.id.desc()).limit(50).all()
        return {
            'kpis': {
                'open_threads': sum(1 for t in threads if t.status in ('OPEN', 'ESCALATED')),
                'escalated_threads': sum(1 for t in threads if t.status == 'ESCALATED'),
                'resolved_threads': sum(1 for t in threads if t.status == 'RESOLVED'),
                'canned_templates': sum(1 for r in replies if r.is_active),
                'pending_escalations': sum(1 for e in escalations if not e.acknowledged),
            },
            'threads': [t.to_dict() for t in threads],
            'canned_replies': [r.to_dict() for r in replies],
            'escalations': [e.to_dict() for e in escalations],
        }

    @staticmethod
    def create_canned_reply(payload: dict) -> dict:
        data = validate_canned_reply(payload)
        code = data['reply_code'] or f"QRY-{uuid.uuid4().hex[:6].upper()}"
        if CannedQuickReply.query.filter_by(reply_code=code).first():
            raise ChatOpsError(f"Reply code '{code}' already exists", 409)
        reply = CannedQuickReply(
            reply_code=code,
            category=data['category'],
            title=data['title'],
            body_template=data['body_template'],
            is_active=True,
        )
        db.session.add(reply)
        db.session.commit()
        return reply.to_dict()

    @staticmethod
    def open_thread(booking_id: int, customer_id: int, priority: str = 'NORMAL') -> dict:
        if booking_id <= 0 or customer_id <= 0:
            raise ChatOpsError("booking_id and customer_id must be positive", 400)
        prio = str(priority or 'NORMAL').upper().strip()
        if prio not in VALID_PRIORITIES:
            raise ChatOpsError(f"Unsupported priority '{prio}'", 400)
        thread = BookingChatThread(
            thread_ref=f"THR-{uuid.uuid4().hex[:10].upper()}",
            booking_id=booking_id,
            customer_id=customer_id,
            priority=prio,
            status='OPEN',
        )
        db.session.add(thread)
        db.session.commit()
        return thread.to_dict()

    @staticmethod
    def post_message(thread_id: int, sender_role: str, sender_id: int, body_text: str) -> dict:
        thread = db.session.get(BookingChatThread, thread_id)
        if not thread:
            raise ChatOpsError("Support thread not found", 404)
        if not str(body_text or '').strip():
            raise ChatOpsError("Message body cannot be empty", 400)
        clean_text, redacted = sanitize_chat_text(body_text)
        msg = ThreadMessage(
            message_ref=f"MSG-{uuid.uuid4().hex[:10].upper()}",
            thread_id=thread.id,
            sender_role=str(sender_role or 'CUSTOMER').upper()[:24],
            sender_id=int(sender_id),
            body_text=clean_text,
            redacted_pii=redacted,
        )
        db.session.add(msg)
        db.session.commit()
        return msg.to_dict()

    @staticmethod
    def escalate_thread(thread_id: int, trigger_reason: str, target_role: str = 'SUPERVISOR') -> dict:
        thread = db.session.get(BookingChatThread, thread_id)
        if not thread:
            raise ChatOpsError("Support thread not found", 404)
        thread.status = 'ESCALATED'
        thread.priority = 'URGENT'
        esc = ChatSlaEscalation(
            escalation_ref=f"ESC-{uuid.uuid4().hex[:10].upper()}",
            thread_id=thread.id,
            trigger_reason=str(trigger_reason or 'SLA breach')[:160],
            escalated_to_role=str(target_role or 'SUPERVISOR').upper()[:32],
            acknowledged=False,
        )
        db.session.add(esc)
        db.session.commit()
        return {'thread': thread.to_dict(), 'escalation': esc.to_dict()}

    @staticmethod
    def update_status(thread_id: int, new_status: str) -> dict:
        st = str(new_status or '').upper().strip()
        if st not in VALID_THREAD_STATUSES:
            raise ChatOpsError(f"Unsupported thread status '{st}'", 400)
        thread = db.session.get(BookingChatThread, thread_id)
        if not thread:
            raise ChatOpsError("Support thread not found", 404)
        thread.status = st
        db.session.commit()
        return thread.to_dict()
