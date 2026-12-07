"""
FIXCONNECT - Warranty Claims Hub, Free Revisit Dispatch & Reserve Arbitration Blueprint (/api/warranty-hub)
"""

from functools import wraps
from flask import Blueprint, Response, g, request

from backend.domains.warranty_claims_hub.service import WarrantyClaimsHubService
from backend.domains.warranty_claims_hub.validators import WarrantyHubError
from backend.middleware.auth_middleware import admin_required, login_required, technician_required
from backend.utils.authz import resolve_customer_id, resolve_technician_id
from backend.utils.response import api_error, api_success

warranty_claims_hub_bp = Blueprint(
    'warranty_claims_hub',
    __name__,
    url_prefix='/api/warranty-hub',
)


def _handle_wc_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except WarrantyHubError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


def _allowed_tech_ids(user) -> set[int]:
    ids = {user.id}
    prof_id = resolve_technician_id(user)
    if prof_id is not None:
        ids.add(prof_id)
    return ids


# ------------------------------------------------------------------
# Executive Analytics & CSV Export
# ------------------------------------------------------------------
@warranty_claims_hub_bp.route('/analytics/overview', methods=['GET'])
@admin_required
@_handle_wc_errors
def get_overview():
    res = WarrantyClaimsHubService.get_executive_analytics(
        period_month=request.args.get('period_month'),
    )
    return api_success(data=res)


@warranty_claims_hub_bp.route('/analytics/export.csv', methods=['GET'])
@admin_required
@_handle_wc_errors
def export_arbitration_csv():
    csv_text = WarrantyClaimsHubService.export_arbitration_csv()
    return Response(
        csv_text,
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename="warranty_claims_arbitration.csv"'},
    )


# ------------------------------------------------------------------
# Warranty Reserve Pool Ledger
# ------------------------------------------------------------------
@warranty_claims_hub_bp.route('/reserve-pools', methods=['POST'])
@admin_required
@_handle_wc_errors
def create_reserve_pool():
    payload = request.get_json(silent=True) or {}
    if request.args.get('upsert') in ('1', 'true', 'yes'):
        payload['upsert'] = True
    res = WarrantyClaimsHubService.create_or_upsert_reserve_pool(
        payload,
        actor_user_id=g.current_user.id,
    )
    status_code = 201 if res['action'] == 'created' else 200
    return api_success(
        data=res,
        message=f"Reserve pool {res['pool']['pool_code']} {res['action']}",
        status_code=status_code,
    )


@warranty_claims_hub_bp.route('/reserve-pools', methods=['GET'])
@admin_required
@_handle_wc_errors
def list_reserve_pools():
    rows = WarrantyClaimsHubService.list_reserve_pools(
        period_month=request.args.get('period_month'),
        appliance_category=request.args.get('appliance_category'),
        solvency_status=request.args.get('solvency_status'),
    )
    return api_success(data={'pools': rows, 'count': len(rows)})


@warranty_claims_hub_bp.route('/reserve-pools/<int:pool_id>', methods=['GET'])
@admin_required
@_handle_wc_errors
def get_reserve_pool(pool_id: int):
    pool = WarrantyClaimsHubService.get_reserve_pool(pool_id)
    return api_success(data={'pool': pool})


@warranty_claims_hub_bp.route('/reserve-pools/<int:pool_id>/top-up', methods=['POST'])
@admin_required
@_handle_wc_errors
def top_up_reserve_pool(pool_id: int):
    payload = request.get_json(silent=True) or {}
    res = WarrantyClaimsHubService.top_up_reserve_pool(
        pool_id,
        amount_inr=payload.get('amount_inr'),
        note=payload.get('note'),
        actor_user_id=g.current_user.id,
    )
    return api_success(data=res, message=f"Reserve pool {res['pool']['pool_code']} topped up")


@warranty_claims_hub_bp.route('/reserve-pools/<int:pool_id>/drawdown', methods=['POST'])
@admin_required
@_handle_wc_errors
def drawdown_reserve_pool(pool_id: int):
    payload = request.get_json(silent=True) or {}
    res = WarrantyClaimsHubService.draw_down_reserve_pool(
        pool_id,
        amount_inr=payload.get('amount_inr'),
        note=payload.get('note'),
        actor_user_id=g.current_user.id,
    )
    return api_success(data=res, message=f"Reserve pool {res['pool']['pool_code']} drawn down")


@warranty_claims_hub_bp.route('/reserve-pools/<int:pool_id>/adequacy', methods=['GET'])
@admin_required
@_handle_wc_errors
def evaluate_reserve_adequacy(pool_id: int):
    res = WarrantyClaimsHubService.evaluate_pool_adequacy(
        pool_id,
        avg_monthly_burn_inr=request.args.get('avg_monthly_burn_inr'),
    )
    return api_success(data=res)


# ------------------------------------------------------------------
# Repeat-Defect Clusters
# ------------------------------------------------------------------
@warranty_claims_hub_bp.route('/clusters', methods=['POST'])
@admin_required
@_handle_wc_errors
def create_or_link_cluster():
    res = WarrantyClaimsHubService.create_or_link_cluster(
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
    )
    status_code = 201 if res['action'] == 'created' else 200
    return api_success(
        data=res,
        message=f"Defect cluster {res['cluster']['cluster_code']} {res['action']}",
        status_code=status_code,
    )


@warranty_claims_hub_bp.route('/clusters', methods=['GET'])
@admin_required
@_handle_wc_errors
def list_clusters():
    rows = WarrantyClaimsHubService.list_defect_clusters(
        appliance_category=request.args.get('appliance_category'),
        status=request.args.get('status'),
        severity_tier=request.args.get('severity_tier'),
    )
    return api_success(data={'clusters': rows, 'count': len(rows)})


@warranty_claims_hub_bp.route('/clusters/<int:cluster_id>/transition', methods=['POST'])
@admin_required
@_handle_wc_errors
def transition_cluster(cluster_id: int):
    payload = request.get_json(silent=True) or {}
    cluster = WarrantyClaimsHubService.transition_cluster(
        cluster_id,
        next_status=payload.get('status'),
        root_cause_label=payload.get('root_cause_label'),
        escalation_notes=payload.get('escalation_notes'),
    )
    return api_success(data={'cluster': cluster}, message=f"Cluster moved to {cluster['status']}")


# ------------------------------------------------------------------
# Free Revisit Dispatches (INR 0.00 Invariant)
# ------------------------------------------------------------------
@warranty_claims_hub_bp.route('/revisits', methods=['POST'])
@login_required
@_handle_wc_errors
def schedule_free_revisit():
    role = (g.current_user.role or '').upper()
    if role not in ('ADMIN', 'CUSTOMER'):
        return api_error("Only customers or admins may initiate free warranty revisits.", status_code=403)

    payload = request.get_json(silent=True) or {}
    if role == 'CUSTOMER':
        cust_id = resolve_customer_id(g.current_user) or g.current_user.id
        payload = {**payload, 'customer_id': cust_id}

    res = WarrantyClaimsHubService.schedule_free_revisit(
        payload,
        actor_user_id=g.current_user.id,
    )
    return api_success(
        data=res,
        message=f"Free revisit {res['dispatch']['dispatch_code']} scheduled at INR 0.00",
        status_code=201,
    )


@warranty_claims_hub_bp.route('/revisits', methods=['GET'])
@login_required
@_handle_wc_errors
def list_free_revisits():
    role = (g.current_user.role or '').upper()
    status = request.args.get('dispatch_status')
    category = request.args.get('appliance_category')

    if role == 'ADMIN':
        rows = WarrantyClaimsHubService.list_revisit_dispatches(
            dispatch_status=status,
            technician_id=request.args.get('technician_id', type=int),
            customer_id=request.args.get('customer_id', type=int),
            appliance_category=category,
        )
    elif role == 'CUSTOMER':
        cust_id = resolve_customer_id(g.current_user) or g.current_user.id
        rows = WarrantyClaimsHubService.list_revisit_dispatches(
            dispatch_status=status,
            customer_id=cust_id,
            appliance_category=category,
        )
    elif role == 'TECHNICIAN':
        tech_ids = _allowed_tech_ids(g.current_user)
        all_rows = WarrantyClaimsHubService.list_revisit_dispatches(
            dispatch_status=status,
            appliance_category=category,
        )
        rows = [
            r for r in all_rows
            if r['assigned_technician_id'] in tech_ids or r['original_technician_id'] in tech_ids
        ]
    else:
        return api_error("Access forbidden.", status_code=403)

    return api_success(data={'revisits': rows, 'count': len(rows)})


@warranty_claims_hub_bp.route('/revisits/<int:dispatch_id>/transition', methods=['POST'])
@login_required
@_handle_wc_errors
def transition_revisit(dispatch_id: int):
    role = (g.current_user.role or '').upper()
    dispatch = WarrantyClaimsHubService.get_revisit_dispatch(dispatch_id)
    if role == 'TECHNICIAN':
        if dispatch.assigned_technician_id not in _allowed_tech_ids(g.current_user):
            return api_error("You can only transition revisits assigned to you.", status_code=403)
    elif role != 'ADMIN':
        return api_error("Only admins or assigned technicians can update revisit dispatch status.", status_code=403)

    payload = request.get_json(silent=True) or {}
    updated = WarrantyClaimsHubService.transition_revisit_dispatch(
        dispatch_id,
        next_status=payload.get('dispatch_status') or payload.get('status'),
        resolution_notes=payload.get('resolution_notes'),
    )
    return api_success(data={'dispatch': updated}, message=f"Revisit moved to {updated['dispatch_status']}")


# ------------------------------------------------------------------
# Technician Rework Chargebacks & Appeal Adjudication
# ------------------------------------------------------------------
@warranty_claims_hub_bp.route('/chargebacks', methods=['GET'])
@login_required
@_handle_wc_errors
def list_chargebacks():
    role = (g.current_user.role or '').upper()
    status = request.args.get('status')
    if role == 'ADMIN':
        tech_filter = request.args.get('technician_id', type=int)
        rows = WarrantyClaimsHubService.list_chargebacks(
            technician_ids={tech_filter} if tech_filter is not None else None,
            status=status,
        )
    elif role == 'TECHNICIAN':
        rows = WarrantyClaimsHubService.list_chargebacks(
            technician_ids=_allowed_tech_ids(g.current_user),
            status=status,
        )
    else:
        return api_error("Chargebacks are restricted to technicians and admins.", status_code=403)

    return api_success(data={'chargebacks': rows, 'count': len(rows)})


@warranty_claims_hub_bp.route('/chargebacks/<int:chargeback_id>/appeal', methods=['POST'])
@technician_required
@_handle_wc_errors
def appeal_chargeback(chargeback_id: int):
    payload = request.get_json(silent=True) or {}
    cb = WarrantyClaimsHubService.submit_chargeback_appeal(
        chargeback_id,
        allowed_technician_ids=_allowed_tech_ids(g.current_user),
        appeal_reason=payload.get('appeal_reason'),
    )
    return api_success(data={'chargeback': cb}, message=f"Appeal submitted for {cb['chargeback_code']}")


@warranty_claims_hub_bp.route('/chargebacks/<int:chargeback_id>/adjudicate', methods=['POST'])
@admin_required
@_handle_wc_errors
def adjudicate_chargeback(chargeback_id: int):
    payload = request.get_json(silent=True) or {}
    cb = WarrantyClaimsHubService.adjudicate_chargeback(
        chargeback_id,
        decision=payload.get('decision') or payload.get('status'),
        adjusted_amount_inr=payload.get('adjusted_amount_inr'),
        adjudication_notes=payload.get('adjudication_notes', ''),
        actor_user_id=g.current_user.id,
    )
    return api_success(data={'chargeback': cb}, message=f"Chargeback {cb['chargeback_code']} adjudicated as {cb['status']}")
