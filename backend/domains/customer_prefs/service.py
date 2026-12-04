"""
FIXCONNECT - Customer Preferences Business Service
Enforces strict ownership/IDOR checks, atomic default address management,
delegate ceilings, estimate approval caps, and booking template lifecycle.
"""

from decimal import Decimal
import uuid

from backend.extensions import db
from backend.models import User
from backend.domains.customer_prefs.models import (
    BookingPreferenceTemplate,
    CustomerSavedAddress,
    HouseholdDelegate,
)
from backend.domains.customer_prefs.prefs_engine import (
    MAX_DELEGATES,
    build_booking_prefill_summary,
    classify_municipal_zone,
    enforce_delegate_ceiling,
    ensure_fallback_default_address,
    evaluate_delegate_estimate_authority,
    get_zone_metadata,
    set_default_address_atomic,
    validate_estimate_approval_cap,
)
from backend.domains.customer_prefs.validators import (
    PrefsNotFoundError,
    PrefsPermissionError,
    PrefsStateError,
    PrefsValidationError,
    validate_address_payload,
    validate_delegate_payload,
    validate_indian_pincode,
    validate_otp_code,
    validate_template_payload,
)


def _gen_ref(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8].upper()}"


def _resolve_target_customer_id(current_user: User, payload: dict | None = None) -> int:
    if current_user.role == 'ADMIN':
        if isinstance(payload, dict) and payload.get('customer_id') is not None:
            try:
                cid = int(payload['customer_id'])
            except (TypeError, ValueError) as exc:
                raise PrefsValidationError("customer_id must be a valid integer.") from exc
            target = db.session.get(User, cid)
            if not target:
                raise PrefsNotFoundError(f"Customer user {cid} not found.")
            return cid
        return current_user.id

    if current_user.role == 'CUSTOMER':
        if isinstance(payload, dict) and payload.get('customer_id') is not None:
            if str(payload['customer_id']) != str(current_user.id):
                raise PrefsPermissionError(
                    "You are not authorized to manage preferences for another customer."
                )
        return current_user.id

    raise PrefsPermissionError("Only customers or administrators can access customer preferences.")


def _resolve_list_customer_id(current_user: User, query_customer_id: int | None = None) -> int | None:
    if current_user.role == 'ADMIN':
        return query_customer_id
    if current_user.role == 'CUSTOMER':
        if query_customer_id is not None and query_customer_id != current_user.id:
            raise PrefsPermissionError(
                "You are not authorized to view another customer's preferences."
            )
        return current_user.id
    raise PrefsPermissionError("Only customers or administrators can access customer preferences.")


def _assert_ownership(record_customer_id: int, current_user: User, resource_label: str) -> None:
    if current_user.role == 'ADMIN':
        return
    if record_customer_id != current_user.id:
        raise PrefsPermissionError(
            f"You are not authorized to access another customer's {resource_label}."
        )


def _get_address_for_actor(address_id: int, current_user: User) -> CustomerSavedAddress:
    addr = db.session.get(CustomerSavedAddress, address_id)
    if not addr:
        raise PrefsNotFoundError(f"Saved address {address_id} not found.")
    _assert_ownership(addr.customer_id, current_user, "saved address")
    return addr


def _get_delegate_for_actor(delegate_id: int, current_user: User) -> HouseholdDelegate:
    delegate = db.session.get(HouseholdDelegate, delegate_id)
    if not delegate:
        raise PrefsNotFoundError(f"Household delegate {delegate_id} not found.")
    _assert_ownership(delegate.customer_id, current_user, "household delegate")
    return delegate


def _get_template_for_actor(template_id: int, current_user: User) -> BookingPreferenceTemplate:
    tpl = db.session.get(BookingPreferenceTemplate, template_id)
    if not tpl:
        raise PrefsNotFoundError(f"Booking preference template {template_id} not found.")
    _assert_ownership(tpl.customer_id, current_user, "booking template")
    return tpl


def _validate_template_address(address_id: int | None, target_customer_id: int, current_user: User) -> int | None:
    if address_id is None:
        return None
    addr = db.session.get(CustomerSavedAddress, address_id)
    if not addr:
        raise PrefsNotFoundError(f"Saved address {address_id} not found.")
    if addr.customer_id != target_customer_id:
        if current_user.role != 'ADMIN':
            raise PrefsPermissionError("You cannot link a template to another customer's address.")
        raise PrefsValidationError("address_id must belong to the same customer as the template.")
    if not addr.active:
        raise PrefsStateError("Cannot link a booking template to an inactive saved address.")
    return addr.id


class CustomerPrefsService:
    """Service layer for customer saved addresses, household delegates & booking templates."""

    # ------------------------------------------------------------------
    # Zone Check
    # ------------------------------------------------------------------
    @staticmethod
    def check_pincode_zone(pincode: str) -> dict:
        normalized_pin = validate_indian_pincode(pincode)
        zone = classify_municipal_zone(normalized_pin)
        meta = get_zone_metadata(zone)
        return {
            'pincode': normalized_pin,
            'municipal_zone': zone,
            **meta,
        }

    # ------------------------------------------------------------------
    # Saved Addresses
    # ------------------------------------------------------------------
    @staticmethod
    def list_addresses(
        current_user: User,
        customer_id: int | None = None,
        include_inactive: bool = False,
        zone_filter: str | None = None,
    ) -> list[dict]:
        target_cid = _resolve_list_customer_id(current_user, customer_id)
        query = CustomerSavedAddress.query
        if target_cid is not None:
            query = query.filter_by(customer_id=target_cid)
        if not include_inactive:
            query = query.filter_by(active=True)
        if zone_filter:
            query = query.filter_by(municipal_zone=zone_filter.strip().upper())

        rows = query.order_by(
            CustomerSavedAddress.is_default.desc(),
            CustomerSavedAddress.updated_at.desc(),
            CustomerSavedAddress.id.desc(),
        ).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def create_address(current_user: User, payload: dict) -> dict:
        target_cid = _resolve_target_customer_id(current_user, payload)
        cleaned = validate_address_payload(payload, partial=False)
        zone = classify_municipal_zone(cleaned['pincode'])

        active_count = CustomerSavedAddress.query.filter_by(
            customer_id=target_cid, active=True
        ).count()
        wants_default = cleaned['is_default']
        should_be_default = (wants_default is True) or (wants_default is None and active_count == 0)

        addr = CustomerSavedAddress(
            address_ref=_gen_ref('ADDR'),
            customer_id=target_cid,
            label=cleaned['label'],
            recipient_name=cleaned['recipient_name'],
            contact_phone=cleaned['contact_phone'],
            street_line=cleaned['street_line'],
            landmark=cleaned['landmark'],
            city=cleaned['city'],
            pincode=cleaned['pincode'],
            municipal_zone=zone,
            floor_and_lift_info=cleaned['floor_and_lift_info'],
            is_default=False,
            active=True,
        )
        db.session.add(addr)
        db.session.flush()

        if should_be_default:
            set_default_address_atomic(target_cid, addr)

        db.session.commit()
        return addr.to_dict()

    @staticmethod
    def get_address(address_id: int, current_user: User) -> dict:
        addr = _get_address_for_actor(address_id, current_user)
        return addr.to_dict()

    @staticmethod
    def update_address(address_id: int, current_user: User, payload: dict) -> dict:
        addr = _get_address_for_actor(address_id, current_user)
        if not addr.active:
            raise PrefsStateError("Cannot update a deactivated address.")

        cleaned = validate_address_payload(payload, partial=True)
        for field in (
            'label',
            'recipient_name',
            'contact_phone',
            'street_line',
            'landmark',
            'city',
            'floor_and_lift_info',
        ):
            if field in cleaned:
                setattr(addr, field, cleaned[field])

        if 'pincode' in cleaned:
            addr.pincode = cleaned['pincode']
            addr.municipal_zone = classify_municipal_zone(cleaned['pincode'])

        if 'is_default' in cleaned:
            if cleaned['is_default'] is True:
                set_default_address_atomic(addr.customer_id, addr)
            else:
                addr.is_default = False

        db.session.commit()
        return addr.to_dict()

    @staticmethod
    def set_default_address(address_id: int, current_user: User) -> dict:
        addr = _get_address_for_actor(address_id, current_user)
        set_default_address_atomic(addr.customer_id, addr)
        db.session.commit()
        return addr.to_dict()

    @staticmethod
    def deactivate_address(address_id: int, current_user: User) -> dict:
        addr = _get_address_for_actor(address_id, current_user)
        if not addr.active:
            raise PrefsStateError("Address is already deactivated.")

        was_default = bool(addr.is_default)
        addr.active = False
        addr.is_default = False
        db.session.flush()

        promoted = None
        if was_default:
            promoted = ensure_fallback_default_address(addr.customer_id)

        db.session.commit()
        return {
            'deactivated_address': addr.to_dict(),
            'fallback_default_address': promoted.to_dict() if promoted else None,
        }

    # ------------------------------------------------------------------
    # Household Delegates
    # ------------------------------------------------------------------
    @staticmethod
    def list_delegates(
        current_user: User,
        customer_id: int | None = None,
        include_inactive: bool = False,
    ) -> dict:
        target_cid = _resolve_list_customer_id(current_user, customer_id)
        query = HouseholdDelegate.query
        if target_cid is not None:
            query = query.filter_by(customer_id=target_cid)
        if not include_inactive:
            query = query.filter_by(active=True)

        rows = query.order_by(
            HouseholdDelegate.emergency_contact.desc(),
            HouseholdDelegate.created_at.asc(),
            HouseholdDelegate.id.asc(),
        ).all()
        active_count = sum(1 for r in rows if r.active)
        return {
            'delegates': [r.to_dict() for r in rows],
            'count': len(rows),
            'active_count': active_count,
            'max_delegates': MAX_DELEGATES,
            'remaining_slots': max(0, MAX_DELEGATES - active_count),
        }

    @staticmethod
    def create_delegate(current_user: User, payload: dict) -> dict:
        target_cid = _resolve_target_customer_id(current_user, payload)
        enforce_delegate_ceiling(target_cid, MAX_DELEGATES)

        cleaned = validate_delegate_payload(payload, partial=False)
        existing_phone = HouseholdDelegate.query.filter_by(
            customer_id=target_cid,
            phone=cleaned['phone'],
            active=True,
        ).first()
        if existing_phone:
            raise PrefsStateError(
                f"An active household delegate with phone {cleaned['phone']} already exists."
            )

        approved_cap = validate_estimate_approval_cap(
            cleaned['can_approve_estimates'],
            cleaned['max_approval_limit_inr'],
        )

        delegate = HouseholdDelegate(
            delegate_ref=_gen_ref('DEL'),
            customer_id=target_cid,
            full_name=cleaned['full_name'],
            relationship=cleaned['relationship'],
            phone=cleaned['phone'],
            can_approve_estimates=cleaned['can_approve_estimates'],
            max_approval_limit_inr=approved_cap,
            emergency_contact=cleaned['emergency_contact'],
            verified_otp_flag=cleaned['verified_otp_flag'],
            active=True,
        )
        db.session.add(delegate)
        db.session.commit()
        return delegate.to_dict()

    @staticmethod
    def get_delegate(delegate_id: int, current_user: User) -> dict:
        delegate = _get_delegate_for_actor(delegate_id, current_user)
        return delegate.to_dict()

    @staticmethod
    def update_delegate(delegate_id: int, current_user: User, payload: dict) -> dict:
        delegate = _get_delegate_for_actor(delegate_id, current_user)
        if not delegate.active:
            raise PrefsStateError("Cannot update a deactivated household delegate.")

        cleaned = validate_delegate_payload(payload, partial=True)

        if 'phone' in cleaned and cleaned['phone'] != delegate.phone:
            dup = HouseholdDelegate.query.filter(
                HouseholdDelegate.customer_id == delegate.customer_id,
                HouseholdDelegate.phone == cleaned['phone'],
                HouseholdDelegate.active.is_(True),
                HouseholdDelegate.id != delegate.id,
            ).first()
            if dup:
                raise PrefsStateError(
                    f"An active household delegate with phone {cleaned['phone']} already exists."
                )
            delegate.phone = cleaned['phone']

        for field in ('full_name', 'relationship', 'emergency_contact', 'verified_otp_flag'):
            if field in cleaned:
                setattr(delegate, field, cleaned[field])

        new_can_approve = cleaned.get('can_approve_estimates', delegate.can_approve_estimates)
        if 'max_approval_limit_inr' in cleaned:
            raw_limit = cleaned['max_approval_limit_inr']
        elif not new_can_approve:
            raw_limit = Decimal('0.00')
        else:
            raw_limit = delegate.max_approval_limit_inr

        delegate.can_approve_estimates = new_can_approve
        delegate.max_approval_limit_inr = validate_estimate_approval_cap(new_can_approve, raw_limit)

        db.session.commit()
        return delegate.to_dict()

    @staticmethod
    def verify_delegate_otp(delegate_id: int, current_user: User, otp_code: str) -> dict:
        delegate = _get_delegate_for_actor(delegate_id, current_user)
        if not delegate.active:
            raise PrefsStateError("Cannot verify OTP for a deactivated delegate.")
        validate_otp_code(otp_code)
        delegate.verified_otp_flag = True
        db.session.commit()
        return delegate.to_dict()

    @staticmethod
    def evaluate_delegate_approval(
        delegate_id: int,
        current_user: User,
        estimate_amount_inr,
    ) -> dict:
        delegate = _get_delegate_for_actor(delegate_id, current_user)
        return evaluate_delegate_estimate_authority(delegate, estimate_amount_inr)

    @staticmethod
    def deactivate_delegate(delegate_id: int, current_user: User) -> dict:
        delegate = _get_delegate_for_actor(delegate_id, current_user)
        if not delegate.active:
            raise PrefsStateError("Household delegate is already deactivated.")
        delegate.active = False
        delegate.can_approve_estimates = False
        delegate.emergency_contact = False
        db.session.commit()
        return delegate.to_dict()

    # ------------------------------------------------------------------
    # Booking Preference Templates
    # ------------------------------------------------------------------
    @staticmethod
    def list_templates(current_user: User, customer_id: int | None = None) -> list[dict]:
        target_cid = _resolve_list_customer_id(current_user, customer_id)
        query = BookingPreferenceTemplate.query
        if target_cid is not None:
            query = query.filter_by(customer_id=target_cid)
        rows = query.order_by(
            BookingPreferenceTemplate.created_at.desc(),
            BookingPreferenceTemplate.id.desc(),
        ).all()
        return [r.to_dict(include_address=True) for r in rows]

    @staticmethod
    def create_template(current_user: User, payload: dict) -> dict:
        target_cid = _resolve_target_customer_id(current_user, payload)
        cleaned = validate_template_payload(payload, partial=False)

        existing = BookingPreferenceTemplate.query.filter(
            BookingPreferenceTemplate.customer_id == target_cid,
            db.func.lower(BookingPreferenceTemplate.template_name) == cleaned['template_name'].lower(),
        ).first()
        if existing:
            raise PrefsStateError(
                f"Booking template '{cleaned['template_name']}' already exists."
            )

        if 'address_id' in cleaned:
            resolved_addr_id = _validate_template_address(
                cleaned['address_id'], target_cid, current_user
            )
        else:
            default_addr = CustomerSavedAddress.query.filter_by(
                customer_id=target_cid, active=True, is_default=True
            ).first()
            resolved_addr_id = default_addr.id if default_addr else None

        tpl = BookingPreferenceTemplate(
            template_ref=_gen_ref('TPL'),
            customer_id=target_cid,
            template_name=cleaned['template_name'],
            appliance_category=cleaned['appliance_category'],
            preferred_slot=cleaned['preferred_slot'],
            address_id=resolved_addr_id,
            preferred_language=cleaned['preferred_language'],
            special_instructions=cleaned['special_instructions'],
            call_before_arrival=cleaned['call_before_arrival'],
        )
        db.session.add(tpl)
        db.session.commit()
        return tpl.to_dict(include_address=True)

    @staticmethod
    def get_template(template_id: int, current_user: User) -> dict:
        tpl = _get_template_for_actor(template_id, current_user)
        return tpl.to_dict(include_address=True)

    @staticmethod
    def update_template(template_id: int, current_user: User, payload: dict) -> dict:
        tpl = _get_template_for_actor(template_id, current_user)
        cleaned = validate_template_payload(payload, partial=True)

        if 'template_name' in cleaned:
            dup = BookingPreferenceTemplate.query.filter(
                BookingPreferenceTemplate.customer_id == tpl.customer_id,
                db.func.lower(BookingPreferenceTemplate.template_name) == cleaned['template_name'].lower(),
                BookingPreferenceTemplate.id != tpl.id,
            ).first()
            if dup:
                raise PrefsStateError(
                    f"Booking template '{cleaned['template_name']}' already exists."
                )
            tpl.template_name = cleaned['template_name']

        if 'address_id' in cleaned:
            tpl.address_id = _validate_template_address(
                cleaned['address_id'], tpl.customer_id, current_user
            )

        for field in (
            'appliance_category',
            'preferred_slot',
            'preferred_language',
            'special_instructions',
            'call_before_arrival',
        ):
            if field in cleaned:
                setattr(tpl, field, cleaned[field])

        db.session.commit()
        return tpl.to_dict(include_address=True)

    @staticmethod
    def delete_template(template_id: int, current_user: User) -> dict:
        tpl = _get_template_for_actor(template_id, current_user)
        snapshot = tpl.to_dict(include_address=False)
        db.session.delete(tpl)
        db.session.commit()
        return snapshot

    # ------------------------------------------------------------------
    # Prefill Summary
    # ------------------------------------------------------------------
    @staticmethod
    def get_prefill_summary(
        current_user: User,
        customer_id: int | None = None,
        template_id: int | None = None,
    ) -> dict:
        target_cid = _resolve_list_customer_id(current_user, customer_id)
        if target_cid is None:
            target_cid = current_user.id
        if template_id is not None:
            tpl = _get_template_for_actor(template_id, current_user)
            if tpl.customer_id != target_cid:
                raise PrefsPermissionError("Template does not belong to target customer.")
        return build_booking_prefill_summary(target_cid, template_id=template_id)
