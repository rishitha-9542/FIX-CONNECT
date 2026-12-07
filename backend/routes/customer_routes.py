"""
FIXCONNECT - Customer Portal Routes (/api/customer)
Powers customer dashboard, profile management, bookings ledger, and warranty records.
"""

from flask import Blueprint, request, g
from backend.models import Customer, Booking, Estimate, Payment, Complaint, RepairRecord, WarrantyCertificate
from backend.services.warranty_service import WarrantyService
from backend.utils.response import api_success, api_error
from backend.middleware.auth_middleware import customer_required

customer_bp = Blueprint('customer', __name__, url_prefix='/api/customer')


@customer_bp.route('/dashboard', methods=['GET'])
@customer_required
def get_customer_dashboard():
    customer = g.current_user.customer_profile
    if not customer:
        return api_error("Customer profile not found", status_code=404)

    # Active bookings (not COMPLETED, CANCELLED, or REPAIR_DEFERRED)
    active_bookings = Booking.query.filter(
        Booking.customer_id == customer.id,
        Booking.status.notin_(['COMPLETED', 'CANCELLED', 'REPAIR_DEFERRED'])
    ).order_by(Booking.created_at.desc()).all()

    # Completed repairs
    completed_repairs = Booking.query.filter_by(
        customer_id=customer.id,
        status='COMPLETED'
    ).count()

    # Pending estimate approvals
    pending_estimates = Estimate.query.join(Booking).filter(
        Booking.customer_id == customer.id,
        Estimate.decision == 'PENDING'
    ).all()

    # Open complaints
    open_complaints = Complaint.query.filter(
        Complaint.customer_id == customer.id,
        Complaint.status.in_(['OPEN', 'INVESTIGATING'])
    ).count()

    # Recent bookings list
    recent_bookings = Booking.query.filter_by(customer_id=customer.id).order_by(Booking.created_at.desc()).limit(10).all()

    return api_success(data={
        'customer': customer.to_dict(),
        'kpis': {
            'active_bookings_count': len(active_bookings),
            'completed_repairs_count': completed_repairs,
            'pending_estimates_count': len(pending_estimates),
            'open_complaints_count': open_complaints
        },
        'active_booking': active_bookings[0].to_dict() if active_bookings else None,
        'recent_bookings': [b.to_dict() for b in recent_bookings],
        'pending_estimates': [e.to_dict() for e in pending_estimates]
    })


@customer_bp.route('/profile', methods=['GET', 'PUT'])
@customer_required
def manage_customer_profile():
    customer = g.current_user.customer_profile
    if not customer:
        return api_error("Customer profile not found", status_code=404)

    if request.method == 'GET':
        return api_success(data=customer.to_dict())

    # PUT update
    data = request.get_json() or {}
    if 'name' in data:
        customer.name = data['name'].strip()
    if 'address' in data:
        customer.address = data['address'].strip()
    if 'area' in data:
        customer.area = data['area'].strip()
    if 'pincode' in data:
        customer.pincode = str(data['pincode']).strip()
    if 'latitude' in data and 'longitude' in data:
        customer.latitude = float(data['latitude'])
        customer.longitude = float(data['longitude'])

    from backend.extensions import db
    db.session.commit()
    return api_success(data=customer.to_dict(), message="Customer profile updated successfully")


@customer_bp.route('/bookings', methods=['GET'])
@customer_required
def get_customer_bookings():
    customer = g.current_user.customer_profile
    if not customer:
        return api_error("Customer profile not found", status_code=404)

    bookings = Booking.query.filter_by(customer_id=customer.id).order_by(Booking.created_at.desc()).all()
    return api_success(data=[b.to_dict() for b in bookings])


@customer_bp.route('/repairs', methods=['GET'])
@customer_required
def get_repair_history():
    customer = g.current_user.customer_profile
    if not customer:
        return api_error("Customer profile not found", status_code=404)

    repairs = RepairRecord.query.filter_by(customer_id=customer.id).order_by(RepairRecord.completed_at.desc()).all()
    certs = {c.booking_id: c.to_dict() for c in WarrantyCertificate.query.filter_by(customer_id=customer.id).all()}
    enriched = []
    for r in repairs:
        item = r.to_dict()
        item['warranty_status'] = WarrantyService.check_warranty_status(r.booking_id)
        item['certificate'] = certs.get(r.booking_id)
        enriched.append(item)
    return api_success(data=enriched)


@customer_bp.route('/complaints', methods=['GET'])
@customer_required
def get_customer_complaints():
    customer = g.current_user.customer_profile
    if not customer:
        return api_error("Customer profile not found", status_code=404)

    complaints = Complaint.query.filter_by(customer_id=customer.id).order_by(Complaint.created_at.desc()).all()
    return api_success(data=[c.to_dict() for c in complaints])
