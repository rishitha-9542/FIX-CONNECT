"""
FIXCONNECT - Insurance Protection Plans & OEM RMA REST Blueprint (/api/insurance-rma)
"""

from functools import wraps
from flask import Blueprint, g, request

from backend.middleware.auth_middleware import admin_required, customer_required, login_required
from backend.utils.response import api_error, api_success
from backend.domains.insurance_rma.service import InsuranceRMAService
from backend.domains.insurance_rma.validators import InsuranceRMAError

insurance_rma_bp = Blueprint('insurance_rma', __name__, url_prefix='/api/insurance-rma')


def _handle_errors(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except InsuranceRMAError as exc:
            return api_error(exc.message, status_code=exc.status_code)
    return wrapper


@insurance_rma_bp.route('/quotes', methods=['POST'])
@login_required
@_handle_errors
def preview_quote():
    quote = InsuranceRMAService.preview_quote(request.get_json(silent=True) or {})
    return api_success(data=quote, message="Protection policy quote generated")


@insurance_rma_bp.route('/policies', methods=['POST'])
@login_required
@_handle_errors
def create_policy():
    payload = request.get_json(silent=True) or {}
    actor = g.current_user
    actor_role = (actor.role or '').lower()
    if actor_role == 'admin' and payload.get('customer_id'):
        target_customer_id = int(payload['customer_id'])
        underwriter_id = actor.id
    elif actor_role in ('customer', 'admin'):
        target_customer_id = actor.id
        underwriter_id = actor.id if actor_role == 'admin' else None
    else:
        return api_error("Only customers or admins can bind protection policies", status_code=403)

    policy = InsuranceRMAService.create_policy(
        payload,
        customer_id=target_customer_id,
        underwritten_by_user_id=underwriter_id,
    )
    return api_success(data=policy, message=f"Policy {policy['policy_number']} issued", status_code=201)


@insurance_rma_bp.route('/policies', methods=['GET'])
@login_required
@_handle_errors
def list_policies():
    actor = g.current_user
    actor_role = (actor.role or '').lower()
    status = request.args.get('status')
    if actor_role == 'admin':
        customer_id = request.args.get('customer_id', type=int)
    elif actor_role == 'customer':
        customer_id = actor.id
    else:
        return api_error("Access restricted to customers and admins", status_code=403)

    rows = InsuranceRMAService.list_policies(customer_id=customer_id, status=status)
    return api_success(data={'policies': rows, 'count': len(rows)})


@insurance_rma_bp.route('/policies/<int:policy_id>', methods=['GET'])
@login_required
@_handle_errors
def get_policy(policy_id: int):
    data = InsuranceRMAService.get_policy(
        policy_id,
        actor_user_id=g.current_user.id,
        actor_role=(g.current_user.role or '').lower(),
    )
    return api_success(data=data)


@insurance_rma_bp.route('/policies/<int:policy_id>/cancel', methods=['POST'])
@login_required
@_handle_errors
def cancel_policy(policy_id: int):
    policy = InsuranceRMAService.cancel_policy(
        policy_id,
        actor_user_id=g.current_user.id,
        actor_role=(g.current_user.role or '').lower(),
    )
    return api_success(data=policy, message="Policy cancelled")


@insurance_rma_bp.route('/claims', methods=['POST'])
@customer_required
@_handle_errors
def submit_claim():
    claim = InsuranceRMAService.submit_claim(
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
        actor_role=(g.current_user.role or '').lower(),
    )
    return api_success(data=claim, message=f"Claim {claim['claim_number']} submitted", status_code=201)


@insurance_rma_bp.route('/claims', methods=['GET'])
@login_required
@_handle_errors
def list_claims():
    actor = g.current_user
    actor_role = (actor.role or '').lower()
    status = request.args.get('status')
    if actor_role == 'admin':
        customer_id = request.args.get('customer_id', type=int)
    elif actor_role == 'customer':
        customer_id = actor.id
    else:
        return api_error("Access restricted to customers and admins", status_code=403)

    rows = InsuranceRMAService.list_claims(customer_id=customer_id, status=status)
    return api_success(data={'claims': rows, 'count': len(rows)})


@insurance_rma_bp.route('/claims/<int:claim_id>/adjudicate', methods=['POST'])
@admin_required
@_handle_errors
def adjudicate_claim(claim_id: int):
    claim = InsuranceRMAService.adjudicate_claim(
        claim_id,
        request.get_json(silent=True) or {},
        admin_user_id=g.current_user.id,
    )
    return api_success(data=claim, message=f"Claim transitioned to {claim['status']}")


@insurance_rma_bp.route('/rma-orders', methods=['POST'])
@admin_required
@_handle_errors
def create_rma_order():
    order = InsuranceRMAService.create_rma_order(
        request.get_json(silent=True) or {},
        actor_user_id=g.current_user.id,
    )
    return api_success(data=order, message=f"RMA {order['rma_number']} created", status_code=201)


@insurance_rma_bp.route('/rma-orders', methods=['GET'])
@admin_required
@_handle_errors
def list_rma_orders():
    rows = InsuranceRMAService.list_rma_orders(
        vendor=request.args.get('vendor'),
        status=request.args.get('status'),
    )
    return api_success(data={'rma_orders': rows, 'count': len(rows)})


@insurance_rma_bp.route('/rma-orders/<int:rma_id>/transition', methods=['POST'])
@admin_required
@_handle_errors
def transition_rma_order(rma_id: int):
    order = InsuranceRMAService.transition_rma_order(rma_id, request.get_json(silent=True) or {})
    return api_success(data=order, message=f"RMA transitioned to {order['return_status']}")


@insurance_rma_bp.route('/rma-orders/<int:rma_id>/credit-notes', methods=['POST'])
@admin_required
@_handle_errors
def issue_vendor_credit(rma_id: int):
    note = InsuranceRMAService.issue_vendor_credit_note(
        rma_id,
        request.get_json(silent=True) or {},
        admin_user_id=g.current_user.id,
    )
    return api_success(data=note, message=f"Vendor credit note {note['credit_ref']} recorded", status_code=201)


@insurance_rma_bp.route('/summary', methods=['GET'])
@admin_required
@_handle_errors
def summary():
    data = InsuranceRMAService.get_summary_analytics()
    return api_success(data=data)
