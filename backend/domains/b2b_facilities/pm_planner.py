"""
FIXCONNECT - B2B Commercial Preventive Maintenance (PM) & SLA Deadline Planner
"""

from datetime import date, datetime, timedelta, timezone
import uuid

from backend.extensions import db
from backend.domains.b2b_facilities.models import CommercialWorkOrder, FacilityAsset, FacilitySite

SLA_HOURS_BY_TIER = {
    'CRITICAL_4H': 4,
    'PRIORITY_8H': 8,
    'STANDARD_24H': 24,
}


def compute_wo_sla_deadline(created_at: datetime, sla_tier: str, priority: str) -> datetime:
    base_hours = SLA_HOURS_BY_TIER.get(sla_tier, 24)
    if priority == 'CRITICAL':
        effective_hours = min(base_hours, 4)
    elif priority == 'HIGH':
        effective_hours = min(base_hours, 12)
    else:
        effective_hours = base_hours
    return created_at + timedelta(hours=effective_hours)


def find_assets_due_for_pm(account_id: int | None = None, as_of: date | None = None) -> list[dict]:
    """Identifies operational/degraded assets whose PM interval has elapsed without an open PM WO."""
    ref_day = as_of or datetime.now(timezone.utc).date()
    query = FacilityAsset.query.join(FacilitySite).filter(
        FacilitySite.is_active.is_(True),
        FacilityAsset.health_status != 'DECOMMISSIONED',
    )
    if account_id is not None:
        query = query.filter(FacilitySite.account_id == account_id)

    due_items: list[dict] = []
    for asset in query.all():
        anchor = asset.last_serviced_on or asset.installed_on
        next_due = anchor + timedelta(days=int(asset.pm_interval_days or 90))
        if next_due <= ref_day:
            active_open = CommercialWorkOrder.query.filter(
                CommercialWorkOrder.asset_id == asset.id,
                CommercialWorkOrder.work_type == 'PREVENTIVE_PM',
                CommercialWorkOrder.status.in_(('OPEN', 'ASSIGNED', 'IN_PROGRESS')),
            ).first()
            due_items.append({
                'asset': asset,
                'site': asset.site,
                'due_since': next_due.isoformat(),
                'days_overdue': (ref_day - next_due).days,
                'has_active_pm_wo': active_open is not None,
            })
    return due_items


def auto_schedule_due_pm_work_orders(
    account_id: int | None = None,
    as_of: date | None = None,
    actor_user_id: int | None = None,
) -> dict:
    """Idempotently opens PREVENTIVE_PM work orders for all overdue assets lacking active PM WOs."""
    due_rows = find_assets_due_for_pm(account_id=account_id, as_of=as_of)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    created_orders: list[dict] = []

    for entry in due_rows:
        if entry['has_active_pm_wo']:
            continue
        asset = entry['asset']
        site = entry['site']
        account = site.account
        if not account or account.status != 'ACTIVE':
            continue

        priority = 'HIGH' if (site.criticality_tier == 'TIER_1' or entry['days_overdue'] >= 15) else 'MEDIUM'
        due_at = compute_wo_sla_deadline(now, account.sla_tier, priority)
        wo = CommercialWorkOrder(
            work_order_number=f"WO-PM-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}",
            account_id=account.id,
            site_id=site.id,
            asset_id=asset.id,
            work_type='PREVENTIVE_PM',
            priority=priority,
            scope_summary=f"Scheduled {asset.pm_interval_days}-day PM for {asset.equipment_type} ({asset.asset_tag})",
            status='OPEN',
            sla_due_at=due_at,
            created_by_user_id=actor_user_id,
            created_at=now,
            updated_at=now,
        )
        db.session.add(wo)
        db.session.flush()
        created_orders.append(wo.to_dict())

    if created_orders:
        db.session.commit()

    return {
        'due_assets_evaluated': len(due_rows),
        'created_work_orders_count': len(created_orders),
        'created_work_orders': created_orders,
    }
