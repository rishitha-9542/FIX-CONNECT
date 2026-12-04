"""
FIXCONNECT - Admin Operations Service
Computes real-time platform statistics, manages customer & technician governance,
booking oversight, knowledge base rules, reliability enforcement, and settings.
"""

import json
import re
from datetime import datetime
from backend.extensions import db
from backend.models import (
    Customer, Technician, Booking, BookingStatusHistory, Payment, Complaint,
    TechnicianVerification, DeviceCategory, Problem, Reliability, ActivityLog
)
from backend.services.notification_service import NotificationService


DEFAULT_PLATFORM_SETTINGS = {
    'booking_fee_inr': 0.0,
    'inspection_fee_inr': 199.0,
    'warranty_days': 30,
    'complaint_sla_hours': 2,
    'no_show_penalty_pts': 10,
    'auto_suspend_threshold': 75,
}


class AdminService:

    @staticmethod
    def _record_audit(admin_user_id: int | None, action: str, entity_type: str, entity_id: str, details: dict | str):
        payload = json.dumps(details) if isinstance(details, dict) else str(details)
        entry = ActivityLog(
            user_id=admin_user_id,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id),
            details=payload,
        )
        db.session.add(entry)

    @staticmethod
    def get_dashboard_kpis() -> dict:
        """Calculates live platform KPIs from database."""
        total_customers = Customer.query.count()
        total_technicians = Technician.query.count()
        active_technicians = Technician.query.filter_by(status='ACTIVE').count()

        active_bookings = Booking.query.filter(
            Booking.status.notin_(['COMPLETED', 'CANCELLED', 'REPAIR_DEFERRED'])
        ).count()

        completed_repairs = Booking.query.filter_by(status='COMPLETED').count()
        pending_verifications = TechnicianVerification.query.filter_by(status='PENDING').count()
        open_complaints = Complaint.query.filter(Complaint.status.in_(['OPEN', 'INVESTIGATING'])).count()

        all_rels = Reliability.query.all()
        total_no_shows = sum(r.no_shows for r in all_rels)

        completed_payments = Payment.query.filter_by(payment_status='COMPLETED').all()
        total_revenue = sum(float(p.amount) for p in completed_payments)

        all_techs = Technician.query.all()
        avg_rating = round(sum(float(t.rating) for t in all_techs) / max(1, len(all_techs)), 2)

        return {
            'total_customers': total_customers,
            'total_technicians': total_technicians,
            'active_technicians': active_technicians,
            'active_bookings': active_bookings,
            'completed_repairs': completed_repairs,
            'pending_verifications': pending_verifications,
            'open_complaints': open_complaints,
            'total_no_shows': total_no_shows,
            'total_revenue': round(total_revenue, 2),
            'platform_revenue_share': round(total_revenue * 0.10, 2),
            'avg_technician_rating': avg_rating
        }

    @staticmethod
    def get_dashboard_analytics() -> dict:
        """Computes live category breakdown and recent status trend metrics for admin dashboard."""
        bookings = Booking.query.order_by(Booking.created_at.asc()).all()
        cat_counts = {}
        monthly_counts = {}
        for b in bookings:
            cat = b.device_category or 'General Appliance'
            cat_counts[cat] = cat_counts.get(cat, 0) + 1
            if b.created_at:
                label = b.created_at.strftime('%b %Y')
                monthly_counts[label] = monthly_counts.get(label, 0) + 1

        palette = ['#2563eb', '#0d9488', '#f59e0b', '#8b5cf6', '#ef4444', '#10b981']
        category_distribution = [
            {'label': label, 'value': count, 'color': palette[idx % len(palette)]}
            for idx, (label, count) in enumerate(sorted(cat_counts.items(), key=lambda kv: -kv[1]))
        ]
        trend_labels = list(monthly_counts.keys())[-6:]
        trend_values = [monthly_counts[lbl] for lbl in trend_labels]
        return {
            'category_distribution': category_distribution,
            'booking_trend': {
                'labels': trend_labels or ['Current'],
                'values': trend_values or [len(bookings)],
            },
        }

    @staticmethod
    def list_customers() -> list[dict]:
        customers = Customer.query.order_by(Customer.created_at.desc()).all()
        items = []
        for cust in customers:
            entry = cust.to_dict()
            entry['status'] = cust.user.status if cust.user else 'ACTIVE'
            entry['bookings_count'] = cust.bookings.count()
            items.append(entry)
        return items

    @staticmethod
    def set_customer_status(customer_id: int, status: str, admin_user_id: int | None = None) -> tuple[bool, str]:
        cust = db.session.get(Customer, customer_id)
        if not cust or not cust.user:
            return False, "Customer not found"

        normalized = str(status or '').upper().strip()
        if normalized not in {'ACTIVE', 'SUSPENDED', 'BLOCKED'}:
            return False, "Invalid customer status. Expected ACTIVE, SUSPENDED, or BLOCKED."

        cust.user.status = normalized
        AdminService._record_audit(
            admin_user_id,
            'CUSTOMER_STATUS_UPDATED',
            'CUSTOMER',
            cust.id,
            {'status': normalized, 'customer_name': cust.name},
        )
        db.session.commit()
        return True, f"Customer {cust.name} status updated to {normalized}."

    @staticmethod
    def list_technicians() -> list[dict]:
        technicians = Technician.query.order_by(Technician.created_at.desc()).all()
        items = []
        for tech in technicians:
            entry = tech.to_dict()
            latest_ver = tech.verifications.order_by(TechnicianVerification.id.desc()).first()
            entry['verification_status'] = (
                latest_ver.status
                if latest_ver
                else ('VERIFIED' if tech.is_verified else 'PENDING')
            )
            rel = tech.reliability_record
            entry['warning_count'] = rel.warning_count if rel else 0
            entry['cancellations'] = rel.cancellations if rel else 0
            entry['is_suspended'] = bool(rel.is_suspended) if rel else tech.status == 'SUSPENDED'
            items.append(entry)
        return items

    @staticmethod
    def verify_technician(technician_id: int, admin_id: int, approve: bool, reason: str = "") -> tuple[bool, str]:
        """Approves or rejects technician verification."""
        tech = db.session.get(Technician, technician_id)
        if not tech:
            return False, "Technician not found"

        ver = TechnicianVerification.query.filter_by(technician_id=technician_id).first()
        if approve:
            tech.is_verified = True
            tech.status = 'ACTIVE'
            if ver:
                ver.status = 'VERIFIED'
                ver.verified_by = admin_id
            msg = f"Technician {tech.name} has been verified and activated."
        else:
            tech.is_verified = False
            if ver:
                ver.status = 'REJECTED'
                ver.rejection_reason = reason
            msg = f"Verification for technician {tech.name} was rejected."

        AdminService._record_audit(
            admin_id,
            'TECHNICIAN_VERIFICATION_DECISION',
            'TECHNICIAN',
            tech.id,
            {'approve': bool(approve), 'reason': reason},
        )
        db.session.commit()
        return True, msg

    @staticmethod
    def set_technician_status(technician_id: int, status: str, admin_id: int | None = None) -> tuple[bool, str]:
        """Sets technician account status: ACTIVE, UNDER_REVIEW, SUSPENDED, BLOCKED."""
        tech = db.session.get(Technician, technician_id)
        if not tech:
            return False, "Technician not found"

        normalized = str(status or '').upper().strip()
        if normalized not in {'ACTIVE', 'UNDER_REVIEW', 'SUSPENDED', 'BLOCKED'}:
            return False, "Invalid status"

        tech.status = normalized
        if normalized in {'SUSPENDED', 'BLOCKED'}:
            tech.availability = 'OFFLINE'
            if tech.reliability_record:
                tech.reliability_record.is_suspended = True
        elif normalized == 'ACTIVE' and tech.reliability_record:
            tech.reliability_record.is_suspended = False

        AdminService._record_audit(
            admin_id,
            'TECHNICIAN_STATUS_UPDATED',
            'TECHNICIAN',
            tech.id,
            {'status': normalized, 'technician_name': tech.name},
        )
        NotificationService.send_notification(
            tech.user_id,
            'Account Governance Notice',
            f"Your FixConnect partner status is now {normalized}.",
            'ACCOUNT_STATUS',
        )
        db.session.commit()
        return True, f"Technician {tech.name} status updated to {normalized}."

    @staticmethod
    def apply_reliability_action(
        technician_id: int,
        action: str,
        penalty_points: int = 5,
        reason: str = "",
        admin_id: int | None = None,
    ) -> tuple[bool, dict | str]:
        """Issues SLA warning, deducts reliability score, or suspends/blocks a technician."""
        tech = db.session.get(Technician, technician_id)
        if not tech:
            return False, "Technician not found"

        rel = tech.reliability_record
        if not rel:
            rel = Reliability(
                technician_id=tech.id,
                rating=tech.rating,
                completed_jobs=tech.completed_jobs,
                no_shows=tech.no_shows,
                reliability_score=tech.reliability_score,
            )
            db.session.add(rel)

        normalized_action = str(action or 'WARN').upper().strip()
        if normalized_action not in {'WARN', 'PENALIZE', 'SUSPEND', 'BLOCK', 'RESTORE'}:
            return False, "Invalid reliability action"

        if normalized_action == 'WARN':
            rel.warning_count = (rel.warning_count or 0) + 1
            title = "SLA Quality Warning Issued"
            message = reason or "Please adhere strictly to booking arrival windows and quality guidelines."
        elif normalized_action == 'PENALIZE':
            pts = max(1, min(50, int(penalty_points or 5)))
            new_score = max(0, int(tech.reliability_score or 95) - pts)
            tech.reliability_score = new_score
            rel.reliability_score = new_score
            settings = AdminService.get_platform_settings()
            if new_score < int(settings['auto_suspend_threshold']):
                tech.status = 'SUSPENDED'
                tech.availability = 'OFFLINE'
                rel.is_suspended = True
            title = f"Reliability Score Adjusted (-{pts} pts)"
            message = reason or f"Your reliability score is now {new_score}/100."
        elif normalized_action == 'SUSPEND':
            tech.status = 'SUSPENDED'
            tech.availability = 'OFFLINE'
            rel.is_suspended = True
            title = "Dispatch Account Suspended"
            message = reason or "Dispatch privileges paused pending quality review."
        elif normalized_action == 'BLOCK':
            tech.status = 'BLOCKED'
            tech.availability = 'OFFLINE'
            rel.is_suspended = True
            title = "Account Permanently Blocked"
            message = reason or "Access revoked for repeated policy violations."
        else:
            tech.status = 'ACTIVE'
            rel.is_suspended = False
            title = "Reliability Standing Restored"
            message = reason or "Your account is active for dispatch assignments."

        rel.last_evaluated_at = datetime.utcnow()
        AdminService._record_audit(
            admin_id,
            f'RELIABILITY_{normalized_action}',
            'TECHNICIAN',
            tech.id,
            {'score': tech.reliability_score, 'warnings': rel.warning_count, 'reason': reason},
        )
        NotificationService.send_notification(tech.user_id, title, message, 'RELIABILITY_ACTION')
        db.session.commit()
        return True, {
            'technician_id': tech.id,
            'status': tech.status,
            'reliability_score': tech.reliability_score,
            'warning_count': rel.warning_count,
            'is_suspended': rel.is_suspended,
        }

    @staticmethod
    def list_bookings(status: str = '', payment_status: str = '', query_text: str = '') -> list[dict]:
        """Returns master admin booking ledger with payment status & optional filters."""
        q = Booking.query.order_by(Booking.created_at.desc())
        if status and status.lower() != 'all':
            q = q.filter(Booking.status == status.upper())

        bookings = q.limit(200).all()
        search = (query_text or '').strip().lower()
        pay_filter = (payment_status or '').strip().upper()
        results = []

        for b in bookings:
            latest_pay = b.payments.order_by(Payment.id.desc()).first()
            pay_state = latest_pay.payment_status if latest_pay else 'PENDING'
            if pay_filter and pay_filter != 'ALL' and pay_state != pay_filter:
                continue

            entry = b.to_dict()
            entry['payment_status'] = pay_state
            entry['payment_amount'] = float(latest_pay.amount) if latest_pay else 0.0
            entry['technician_avatar'] = b.technician.avatar_url if b.technician else None

            if search:
                haystack = ' '.join([
                    str(b.id),
                    str(entry.get('customer_name') or ''),
                    str(entry.get('technician_name') or ''),
                    str(b.device_category or ''),
                    str(b.customer_area or ''),
                ]).lower()
                if search not in haystack:
                    continue
            results.append(entry)
        return results

    @staticmethod
    def reassign_booking(booking_id: str, technician_id: int, reason: str = '', admin_id: int | None = None) -> tuple[bool, dict | str]:
        booking = db.session.get(Booking, booking_id)
        if not booking:
            return False, "Booking not found"
        if booking.status in {'COMPLETED', 'CANCELLED', 'REPAIR_DEFERRED'}:
            return False, f"Cannot reassign terminal booking in {booking.status} state"

        new_tech = db.session.get(Technician, int(technician_id))
        if not new_tech or new_tech.status != 'ACTIVE':
            return False, "Target technician must exist and be ACTIVE"

        prev_tech_id = booking.technician_id
        booking.technician_id = new_tech.id
        note = reason or f"Admin reassigned from Tech #{prev_tech_id} to {new_tech.name}"
        db.session.add(BookingStatusHistory(
            booking_id=booking.id,
            from_status=booking.status,
            to_status=booking.status,
            changed_by_user_id=admin_id,
            notes=note,
        ))
        AdminService._record_audit(
            admin_id,
            'BOOKING_REASSIGNED',
            'BOOKING',
            booking.id,
            {'from_technician_id': prev_tech_id, 'to_technician_id': new_tech.id, 'reason': note},
        )
        if booking.customer:
            NotificationService.send_notification(
                booking.customer.user_id,
                'Technician Reassigned',
                f"Booking {booking.id} has been assigned to {new_tech.name}.",
                'BOOKING_REASSIGNED',
            )
        NotificationService.send_notification(
            new_tech.user_id,
            'Priority Admin Dispatch',
            f"Admin assigned booking {booking.id} ({booking.device_category}) to you.",
            'BOOKING_REASSIGNED',
        )
        db.session.commit()
        return True, booking.to_dict()

    @staticmethod
    def cancel_booking(booking_id: str, reason: str = '', admin_id: int | None = None) -> tuple[bool, dict | str]:
        booking = db.session.get(Booking, booking_id)
        if not booking:
            return False, "Booking not found"
        if booking.status in {'COMPLETED', 'CANCELLED'}:
            return False, f"Booking is already {booking.status}"

        prev_status = booking.status
        booking.status = 'CANCELLED'
        booking.cancellation_reason = reason or 'Cancelled by platform administration'
        db.session.add(BookingStatusHistory(
            booking_id=booking.id,
            from_status=prev_status,
            to_status='CANCELLED',
            changed_by_user_id=admin_id,
            notes=booking.cancellation_reason,
        ))
        AdminService._record_audit(
            admin_id,
            'BOOKING_ADMIN_CANCELLED',
            'BOOKING',
            booking.id,
            {'previous_status': prev_status, 'reason': booking.cancellation_reason},
        )
        if booking.customer:
            NotificationService.send_notification(
                booking.customer.user_id,
                'Booking Cancelled by Support',
                f"Booking {booking.id} was cancelled: {booking.cancellation_reason}",
                'BOOKING_CANCELLED',
            )
        db.session.commit()
        return True, booking.to_dict()

    @staticmethod
    def create_kb_problem(data: dict, admin_id: int | None = None) -> tuple[bool, dict | str]:
        category_id = data.get('category_id')
        category_name = str(data.get('category_name') or '').strip()

        category = db.session.get(DeviceCategory, int(category_id)) if category_id else None
        if not category and category_name:
            category = DeviceCategory.query.filter(
                db.func.lower(DeviceCategory.name) == category_name.lower()
            ).first()
            if not category:
                slug = re.sub(r'[^a-z0-9]+', '-', category_name.lower()).strip('-') or 'appliance'
                category = DeviceCategory(slug=slug[:50], name=category_name[:100])
                db.session.add(category)
                db.session.flush()
        if not category:
            return False, "Valid device category is required"

        symptom = str(data.get('symptom') or '').strip()
        possible_causes = str(data.get('possible_causes') or '').strip()
        basic_checks = str(data.get('basic_checks') or '').strip()
        suggested_solution = str(data.get('suggested_solution') or possible_causes).strip()
        severity = str(data.get('severity') or 'MEDIUM').upper().strip()
        if severity not in {'LOW', 'MEDIUM', 'HIGH', 'CRITICAL'}:
            severity = 'MEDIUM'

        if not symptom or not possible_causes or not basic_checks:
            return False, "symptom, possible_causes, and basic_checks are required"

        problem = Problem(
            category_id=category.id,
            symptom=symptom[:255],
            description=str(data.get('description') or '').strip() or None,
            possible_causes=possible_causes,
            basic_checks=basic_checks,
            suggested_solution=suggested_solution,
            severity=severity,
        )
        db.session.add(problem)
        db.session.flush()
        AdminService._record_audit(
            admin_id,
            'KB_PROBLEM_CREATED',
            'KNOWLEDGE_BASE',
            problem.id,
            {'category': category.name, 'symptom': problem.symptom, 'severity': problem.severity},
        )
        db.session.commit()
        return True, problem.to_dict()

    @staticmethod
    def delete_kb_problem(problem_id: int, admin_id: int | None = None) -> tuple[bool, str]:
        problem = db.session.get(Problem, problem_id)
        if not problem:
            return False, "Knowledge base problem not found"
        symptom = problem.symptom
        db.session.delete(problem)
        AdminService._record_audit(
            admin_id,
            'KB_PROBLEM_DELETED',
            'KNOWLEDGE_BASE',
            problem_id,
            {'symptom': symptom},
        )
        db.session.commit()
        return True, f"Problem '{symptom}' removed from knowledge base."

    @staticmethod
    def get_platform_settings() -> dict:
        latest = (
            ActivityLog.query
            .filter_by(action='PLATFORM_SETTINGS_UPDATED', entity_type='PLATFORM_CONFIG')
            .order_by(ActivityLog.id.desc())
            .first()
        )
        settings = dict(DEFAULT_PLATFORM_SETTINGS)
        if latest and latest.details:
            try:
                parsed = json.loads(latest.details)
                if isinstance(parsed, dict):
                    settings.update(parsed)
            except ValueError:
                pass
        settings['booking_fee_inr'] = 0.0
        return settings

    @staticmethod
    def update_platform_settings(data: dict, admin_id: int | None = None) -> tuple[bool, dict | str]:
        current = AdminService.get_platform_settings()
        if data.get('booking_fee_inr') not in (None, 0, 0.0, '0'):
            return False, "Customer booking fee is strictly fixed at INR 0"

        numeric_rules = {
            'inspection_fee_inr': (float, 0.0, 2000.0),
            'warranty_days': (int, 7, 365),
            'complaint_sla_hours': (int, 1, 72),
            'no_show_penalty_pts': (int, 1, 50),
            'auto_suspend_threshold': (int, 20, 95),
        }
        for key, (caster, min_v, max_v) in numeric_rules.items():
            if key in data and data[key] is not None:
                try:
                    val = caster(data[key])
                except (ValueError, TypeError):
                    return False, f"{key} must be numeric"
                if val < min_v or val > max_v:
                    return False, f"{key} must be between {min_v} and {max_v}"
                current[key] = val

        current['booking_fee_inr'] = 0.0
        AdminService._record_audit(
            admin_id,
            'PLATFORM_SETTINGS_UPDATED',
            'PLATFORM_CONFIG',
            'GLOBAL',
            current,
        )
        db.session.commit()
        return True, current
