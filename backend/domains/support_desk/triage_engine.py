"""
FIXCONNECT - Deterministic Support Triage & Load-Balanced Assignment Engine
Zero external NLP dependencies: keyword + severity rule matrix and agent load balancer.
"""

from dataclasses import dataclass
from sqlalchemy import func

from backend.extensions import db
from backend.models import User
from backend.domains.support_desk.models import SupportTicket

PRIORITY_RANK = {
    'LOW': 1,
    'MEDIUM': 2,
    'HIGH': 3,
    'URGENT': 4,
}

CATEGORY_TO_QUEUE = {
    'SAFETY': 'SAFETY_DESK',
    'FRAUD': 'TRUST_AND_SAFETY',
    'BILLING': 'BILLING_FINANCE',
    'LOGISTICS': 'DISPATCH_OPS',
    'TECHNICAL': 'TECH_ESCALATIONS',
    'ACCOUNT': 'ACCOUNT_ACCESS',
    'GENERAL': 'GENERAL_SUPPORT',
}

TRIAGE_RULES = (
    {
        'name': 'safety_hazard',
        'category': 'SAFETY',
        'queue_name': 'SAFETY_DESK',
        'min_priority': 'URGENT',
        'weight': 100,
        'tag': 'safety-critical',
        'keywords': (
            'gas leak',
            'electric shock',
            'short circuit',
            'burning smell',
            'refrigerant leak',
            'live wire',
            'sparking',
            'spark',
            'shock',
            'smoke',
            'fire',
            'explosion',
        ),
    },
    {
        'name': 'fraud_security',
        'category': 'FRAUD',
        'queue_name': 'TRUST_AND_SAFETY',
        'min_priority': 'HIGH',
        'weight': 85,
        'tag': 'fraud-alert',
        'keywords': (
            'otp scam',
            'impersonation',
            'impersonating',
            'fake technician',
            'unauthorized charge',
            'phishing',
            'scam',
            'fraud',
            'extortion',
            'stolen',
        ),
    },
    {
        'name': 'billing_finance',
        'category': 'BILLING',
        'queue_name': 'BILLING_FINANCE',
        'min_priority': 'MEDIUM',
        'weight': 60,
        'tag': 'billing-review',
        'keywords': (
            'double charged',
            'payment failed',
            'overcharged',
            'overcharge',
            'refund',
            'gst',
            'invoice',
            'billing',
            'receipt',
        ),
    },
    {
        'name': 'logistics_dispatch',
        'category': 'LOGISTICS',
        'queue_name': 'DISPATCH_OPS',
        'min_priority': 'MEDIUM',
        'weight': 50,
        'tag': 'dispatch-delay',
        'keywords': (
            'no-show',
            'no show',
            'did not arrive',
            'late arrival',
            'cancelled visit',
            'reschedule',
            'delayed',
        ),
    },
    {
        'name': 'technical_warranty',
        'category': 'TECHNICAL',
        'queue_name': 'TECH_ESCALATIONS',
        'min_priority': 'MEDIUM',
        'weight': 45,
        'tag': 'tech-escalation',
        'keywords': (
            'damaged during repair',
            'repeat issue',
            'warranty claim',
            'app crash',
            'login error',
            '500 error',
            'appliance broken',
        ),
    },
    {
        'name': 'account_access',
        'category': 'ACCOUNT',
        'queue_name': 'ACCOUNT_ACCESS',
        'min_priority': 'LOW',
        'weight': 35,
        'tag': 'account-ops',
        'keywords': (
            'delete account',
            'profile update',
            'kyc',
            'verification',
            'suspended',
            'blocked',
            'password',
        ),
    },
)

URGENCY_BOOST_KEYWORDS = ('urgent', 'emergency', 'asap', 'immediately', 'critical')


@dataclass(frozen=True)
class TriageResult:
    category: str
    queue_name: str
    priority: str
    tags: list[str]
    severity_score: int
    matched_rules: list[str]


def _max_priority(p1: str, p2: str) -> str:
    return p1 if PRIORITY_RANK.get(p1, 0) >= PRIORITY_RANK.get(p2, 0) else p2


def classify_ticket(
    subject: str,
    description: str,
    requested_category: str = 'GENERAL',
    requested_priority: str = 'MEDIUM',
    existing_tags: list[str] | None = None,
) -> TriageResult:
    """
    Scores subject + description deterministically to assign queue, upgrade priority,
    override category when high-severity safety/fraud/billing signals appear, and enrich tags.
    """
    text = f"{subject or ''} {description or ''}".lower()
    tags = list(existing_tags or [])
    matched_rules: list[str] = []

    best_rule = None
    severity_score = PRIORITY_RANK.get(requested_priority, 2) * 15

    for rule in TRIAGE_RULES:
        hits = [kw for kw in rule['keywords'] if kw in text]
        if hits:
            matched_rules.append(f"{rule['name']}:{hits[0]}")
            if rule['tag'] not in tags:
                tags.append(rule['tag'])
            severity_score += rule['weight'] + (len(hits) - 1) * 5
            if best_rule is None or rule['weight'] > best_rule['weight']:
                best_rule = rule

    effective_category = requested_category
    effective_priority = requested_priority

    if best_rule is not None:
        # Safety & Fraud always override requested category; otherwise override only if GENERAL
        # or if a specific higher-weight rule matched.
        if best_rule['category'] in ('SAFETY', 'FRAUD') or requested_category == 'GENERAL':
            effective_category = best_rule['category']
        elif best_rule['weight'] >= 60:
            effective_category = best_rule['category']
        effective_priority = _max_priority(effective_priority, best_rule['min_priority'])

    if any(kw in text for kw in URGENCY_BOOST_KEYWORDS):
        matched_rules.append('urgency_keyword')
        severity_score += 20
        effective_priority = _max_priority(effective_priority, 'HIGH')
        if 'urgent-signal' not in tags:
            tags.append('urgent-signal')

    queue_name = CATEGORY_TO_QUEUE.get(effective_category, 'GENERAL_SUPPORT')
    return TriageResult(
        category=effective_category,
        queue_name=queue_name,
        priority=effective_priority,
        tags=tags[:10],
        severity_score=severity_score,
        matched_rules=matched_rules,
    )


def select_balanced_agent(candidate_agent_ids: list[int] | None = None) -> User | None:
    """
    Picks the active ADMIN agent with the fewest active (non-RESOLVED, non-CLOSED) tickets.
    Ties break deterministically by lowest User.id.
    """
    agent_query = User.query.filter_by(role='ADMIN', status='ACTIVE')
    if candidate_agent_ids:
        agent_query = agent_query.filter(User.id.in_(candidate_agent_ids))
    agents = agent_query.order_by(User.id.asc()).all()
    if not agents:
        return None

    agent_ids = [a.id for a in agents]
    counts_rows = (
        db.session.query(SupportTicket.assigned_agent_user_id, func.count(SupportTicket.id))
        .filter(
            SupportTicket.assigned_agent_user_id.in_(agent_ids),
            SupportTicket.status.notin_(('RESOLVED', 'CLOSED')),
        )
        .group_by(SupportTicket.assigned_agent_user_id)
        .all()
    )
    load_map = {agent_id: count for agent_id, count in counts_rows}
    return min(agents, key=lambda agent: (load_map.get(agent.id, 0), agent.id))
