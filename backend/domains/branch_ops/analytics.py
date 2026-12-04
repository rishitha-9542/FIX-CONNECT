"""
FIXCONNECT - Branch Operations SLA & Network Analytics
Computes branch scorecards: utilization %, active technician headcount & FTE,
escalation inbound/outbound ratios, royalty revenue totals, and operational risk flags.
"""

from decimal import Decimal

from backend.domains.branch_ops.capacity_scheduler import get_7day_utilization_forecast
from backend.domains.branch_ops.models import (
    BranchEscalationTransfer,
    BranchRoyaltySettlement,
    BranchStaffAssignment,
    ServiceBranch,
)


def compute_branch_scorecard(branch: ServiceBranch) -> dict:
    """Builds an SLA and financial scorecard for a single ServiceBranch."""
    active_staff = BranchStaffAssignment.query.filter_by(
        branch_id=branch.id,
        status='ACTIVE',
    ).all()
    active_tech_count = len(active_staff)
    total_fte = round(sum(s.allocation_pct for s in active_staff) / 100.0, 2)

    forecast = get_7day_utilization_forecast(branch.id)
    utilization_pct = forecast['utilization_pct']

    inbound_escalations = BranchEscalationTransfer.query.filter_by(
        to_branch_id=branch.id
    ).count()
    outbound_escalations = BranchEscalationTransfer.query.filter_by(
        from_branch_id=branch.id
    ).count()
    pending_outbound = BranchEscalationTransfer.query.filter_by(
        from_branch_id=branch.id,
        status='REQUESTED',
    ).count()

    if outbound_escalations > 0:
        escalation_io_ratio = round(inbound_escalations / outbound_escalations, 2)
    else:
        escalation_io_ratio = float(inbound_escalations) if inbound_escalations > 0 else 0.0

    settlements = BranchRoyaltySettlement.query.filter_by(branch_id=branch.id).all()
    recognized = [s for s in settlements if s.status in ('APPROVED', 'SETTLED')]
    settled_only = [s for s in settlements if s.status == 'SETTLED']

    total_gross = sum((Decimal(str(s.gross_revenue or 0)) for s in recognized), Decimal('0.00'))
    net_royalty_revenue = sum(
        (Decimal(str(s.royalty_fee or 0)) + Decimal(str(s.marketing_fee or 0)) for s in recognized),
        Decimal('0.00'),
    )
    total_remitted = sum(
        (Decimal(str(s.net_franchise_remittance or 0)) for s in settled_only),
        Decimal('0.00'),
    )
    disputed_count = sum(1 for s in settlements if s.status == 'DISPUTED')

    risk_flags = []
    if branch.status == 'SUSPENDED':
        risk_flags.append('BRANCH_SUSPENDED')
    if branch.status == 'ACTIVE' and active_tech_count == 0:
        risk_flags.append('NO_ACTIVE_STAFF')
    if utilization_pct >= 85.0:
        risk_flags.append('HIGH_UTILIZATION_OVER_85_PCT')
    if outbound_escalations >= 3 and outbound_escalations > inbound_escalations:
        risk_flags.append('HIGH_OUTBOUND_ESCALATIONS')
    if disputed_count > 0:
        risk_flags.append('DISPUTED_ROYALTY_SETTLEMENT')

    if 'BRANCH_SUSPENDED' in risk_flags or 'NO_ACTIVE_STAFF' in risk_flags or len(risk_flags) >= 2:
        sla_health = 'AT_RISK'
    elif risk_flags:
        sla_health = 'WATCH'
    else:
        sla_health = 'HEALTHY'

    return {
        'branch_id': branch.id,
        'branch_code': branch.branch_code,
        'branch_name': branch.name,
        'branch_type': branch.branch_type,
        'city': branch.city,
        'status': branch.status,
        'utilization_pct': utilization_pct,
        'active_tech_count': active_tech_count,
        'total_fte': total_fte,
        'escalation_inbound_count': inbound_escalations,
        'escalation_outbound_count': outbound_escalations,
        'escalation_pending_outbound': pending_outbound,
        'escalation_inbound_outbound_ratio': escalation_io_ratio,
        'recognized_gross_revenue': float(total_gross),
        'net_royalty_revenue': float(net_royalty_revenue),
        'settled_remittance_total': float(total_remitted),
        'disputed_settlements': disputed_count,
        'risk_flags': risk_flags,
        'sla_health': sla_health,
    }


def get_network_overview() -> dict:
    """Aggregates network-wide branch operations KPIs and individual SLA scorecards."""
    branches = ServiceBranch.query.order_by(ServiceBranch.id.asc()).all()
    scorecards = [compute_branch_scorecard(b) for b in branches]

    by_status = {'ONBOARDING': 0, 'ACTIVE': 0, 'SUSPENDED': 0, 'CLOSED': 0}
    by_type = {'COMPANY_HUB': 0, 'FRANCHISE': 0, 'EXPRESS_KIOSK': 0}
    for b in branches:
        by_status[b.status] = by_status.get(b.status, 0) + 1
        by_type[b.branch_type] = by_type.get(b.branch_type, 0) + 1

    active_cards = [c for c in scorecards if c['status'] == 'ACTIVE']
    avg_utilization = (
        round(sum(c['utilization_pct'] for c in active_cards) / len(active_cards), 2)
        if active_cards
        else 0.0
    )

    return {
        'total_branches': len(branches),
        'status_breakdown': by_status,
        'type_breakdown': by_type,
        'total_active_staff': sum(c['active_tech_count'] for c in scorecards),
        'average_active_utilization_pct': avg_utilization,
        'total_net_royalty_revenue': round(sum(c['net_royalty_revenue'] for c in scorecards), 2),
        'total_settled_remittance': round(sum(c['settled_remittance_total'] for c in scorecards), 2),
        'at_risk_branches': sum(1 for c in scorecards if c['sla_health'] == 'AT_RISK'),
        'scorecards': scorecards,
    }
