"""
Unit tests for customer_prefs validators and prefs_engine business logic.
"""

from decimal import Decimal
import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import User
import backend.domains.customer_prefs.models  # noqa: F401
from backend.domains.customer_prefs.models import CustomerSavedAddress, HouseholdDelegate
from backend.domains.customer_prefs.prefs_engine import (
    MAX_DELEGATES,
    classify_municipal_zone,
    enforce_delegate_ceiling,
    ensure_fallback_default_address,
    evaluate_delegate_estimate_authority,
    get_zone_metadata,
    set_default_address_atomic,
    validate_estimate_approval_cap,
)
from backend.domains.customer_prefs.validators import (
    PrefsStateError,
    PrefsValidationError,
    validate_indian_phone,
    validate_indian_pincode,
)


@pytest.fixture()
def prefs_unit_app():
    app = create_app('testing')
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _create_user(email: str, phone: str) -> User:
    user = User(email=email, phone=phone, password_hash='x', role='CUSTOMER', status='ACTIVE')
    db.session.add(user)
    db.session.commit()
    return user


def test_indian_pincode_validation():
    assert validate_indian_pincode('520010') == '520010'
    assert validate_indian_pincode(' 521 108 ') == '521108'

    for bad in ('', None, '020010', '52001', '5200100', '52A010', 'abcdef'):
        with pytest.raises(PrefsValidationError):
            validate_indian_pincode(bad)


def test_indian_mobile_validation_and_normalization():
    assert validate_indian_phone('9876543210') == '9876543210'
    assert validate_indian_phone('+91 98765-43210') == '9876543210'
    assert validate_indian_phone('+916123456789') == '6123456789'

    for bad in ('', None, '5876543210', '1234567890', '987654321', '98765432101', '98765abcde'):
        with pytest.raises(PrefsValidationError):
            validate_indian_phone(bad)


def test_vijayawada_municipal_zone_classification():
    assert classify_municipal_zone('520001') == 'VIJAYAWADA_CORE'
    assert classify_municipal_zone('520010') == 'VIJAYAWADA_CORE'
    assert classify_municipal_zone('520015') == 'VIJAYAWADA_CORE'

    assert classify_municipal_zone('521001') == 'VIJAYAWADA_PERI_URBAN'
    assert classify_municipal_zone('521108') == 'VIJAYAWADA_PERI_URBAN'

    assert classify_municipal_zone('520016') == 'EXTERNAL_SERVICE_ZONE'
    assert classify_municipal_zone('500001') == 'EXTERNAL_SERVICE_ZONE'

    core_meta = get_zone_metadata('VIJAYAWADA_CORE')
    assert core_meta['express_eligible'] is True
    assert core_meta['dispatch_sla_minutes'] == 60


def test_estimate_approval_cap_validation():
    assert validate_estimate_approval_cap(False, '0.00') == Decimal('0.00')
    assert validate_estimate_approval_cap(False, None) == Decimal('0.00')
    assert validate_estimate_approval_cap(True, '2499.995') == Decimal('2500.00')
    assert validate_estimate_approval_cap(True, '50000.00') == Decimal('50000.00')

    with pytest.raises(PrefsValidationError):
        validate_estimate_approval_cap(False, '500.00')

    with pytest.raises(PrefsValidationError):
        validate_estimate_approval_cap(True, '0.00')

    with pytest.raises(PrefsValidationError):
        validate_estimate_approval_cap(True, '50000.01')


def test_atomic_default_address_toggle_and_fallback(prefs_unit_app):
    with prefs_unit_app.app_context():
        user = _create_user('unit.addr@fixconnect.test', '9000000011')
        a1 = CustomerSavedAddress(
            address_ref='ADDR-U1',
            customer_id=user.id,
            label='HOME',
            recipient_name='Ravi',
            contact_phone='9000000011',
            street_line='10-1 Benz Circle',
            city='Vijayawada',
            pincode='520010',
            municipal_zone='VIJAYAWADA_CORE',
            is_default=True,
            active=True,
        )
        a2 = CustomerSavedAddress(
            address_ref='ADDR-U2',
            customer_id=user.id,
            label='OFFICE',
            recipient_name='Ravi Office',
            contact_phone='9000000011',
            street_line='22 MG Road',
            city='Vijayawada',
            pincode='520002',
            municipal_zone='VIJAYAWADA_CORE',
            is_default=False,
            active=True,
        )
        a3_inactive = CustomerSavedAddress(
            address_ref='ADDR-U3',
            customer_id=user.id,
            label='PARENTS',
            recipient_name='Ravi Parents',
            contact_phone='9000000011',
            street_line='Old Town Lane',
            city='Vijayawada',
            pincode='520001',
            municipal_zone='VIJAYAWADA_CORE',
            is_default=False,
            active=False,
        )
        db.session.add_all([a1, a2, a3_inactive])
        db.session.commit()

        set_default_address_atomic(user.id, a2)
        db.session.commit()
        db.session.refresh(a1)
        db.session.refresh(a2)
        assert a1.is_default is False
        assert a2.is_default is True

        with pytest.raises(PrefsStateError):
            set_default_address_atomic(user.id, a3_inactive)

        a2.active = False
        a2.is_default = False
        db.session.flush()
        promoted = ensure_fallback_default_address(user.id)
        db.session.commit()
        assert promoted is not None
        assert promoted.id == a1.id
        assert a1.is_default is True


def test_delegate_ceiling_and_estimate_authority_evaluation(prefs_unit_app):
    with prefs_unit_app.app_context():
        user = _create_user('unit.del@fixconnect.test', '9000000022')
        delegates = []
        for idx in range(MAX_DELEGATES):
            d = HouseholdDelegate(
                delegate_ref=f'DEL-U{idx}',
                customer_id=user.id,
                full_name=f'Member {idx}',
                relationship='SIBLING',
                phone=f'987654320{idx}',
                can_approve_estimates=(idx == 0),
                max_approval_limit_inr=Decimal('3500.00') if idx == 0 else Decimal('0.00'),
                emergency_contact=(idx == 0),
                verified_otp_flag=False,
                active=True,
            )
            delegates.append(d)
        db.session.add_all(delegates)
        db.session.commit()

        with pytest.raises(PrefsStateError):
            enforce_delegate_ceiling(user.id, MAX_DELEGATES)

        primary = delegates[0]
        res_unverified = evaluate_delegate_estimate_authority(primary, '2000.00')
        assert res_unverified['authorized'] is False
        assert res_unverified['reason'] == 'OTP_VERIFICATION_REQUIRED'

        primary.verified_otp_flag = True
        db.session.commit()

        res_ok = evaluate_delegate_estimate_authority(primary, '2000.00')
        assert res_ok['authorized'] is True
        assert res_ok['reason'] == 'AUTHORIZED'
        assert res_ok['remaining_headroom_inr'] == 1500.0

        res_over = evaluate_delegate_estimate_authority(primary, '4000.00')
        assert res_over['authorized'] is False
        assert res_over['reason'] == 'EXCEEDS_APPROVAL_CAP'

        res_disabled = evaluate_delegate_estimate_authority(delegates[1], '500.00')
        assert res_disabled['authorized'] is False
        assert res_disabled['reason'] == 'APPROVAL_PERMISSION_DISABLED'

        delegates[1].active = False
        db.session.commit()
        assert enforce_delegate_ceiling(user.id, MAX_DELEGATES) == 4
