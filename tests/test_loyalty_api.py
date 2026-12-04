"""
API integration, referral qualification, tier upgrade, coin expiry,
and strict RBAC/IDOR tests for Customer Loyalty (/api/loyalty/*).
"""

from datetime import date, datetime, timedelta, timezone
import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import Customer, User
import backend.domains.customer_loyalty.models  # noqa: F401 - register loy_* tables before db.create_all()
from backend.domains.customer_loyalty.models import CoinLedgerTransaction, LoyaltyWallet
from backend.domains.customer_loyalty.routes import customer_loyalty_bp


@pytest.fixture()
def loyalty_app():
    app = create_app("testing")
    if "customer_loyalty" not in app.blueprints:
        app.register_blueprint(customer_loyalty_bp)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _seed_users():
    c1 = User(email="loy.c1@fixconnect.test", phone="9200000001", password_hash="x", role="CUSTOMER", status="ACTIVE")
    c2 = User(email="loy.c2@fixconnect.test", phone="9200000002", password_hash="x", role="CUSTOMER", status="ACTIVE")
    t1 = User(email="loy.t1@fixconnect.test", phone="9200000003", password_hash="x", role="TECHNICIAN", status="ACTIVE")
    a1 = User(email="loy.a1@fixconnect.test", phone="9200000004", password_hash="x", role="ADMIN", status="ACTIVE")
    db.session.add_all([c1, c2, t1, a1])
    db.session.flush()
    db.session.add_all([
        Customer(user_id=c1.id, name="Lakshmi Rao", address="MG Road", area="MG Road", city="Vijayawada", pincode="520010"),
        Customer(user_id=c2.id, name="Kiran Babu", address="Autonagar", area="Autonagar", city="Vijayawada", pincode="520007"),
    ])
    db.session.commit()
    return c1.id, c2.id, t1.id, a1.id


def test_wallet_earn_tier_upgrade_and_capped_redemption(loyalty_app):
    with loyalty_app.app_context():
        c1_id, _c2_id, _t1_id, _a1_id = _seed_users()

    client = loyalty_app.test_client()

    # Auto-provision wallet with 100 signup bonus coins
    w_resp = client.get("/api/loyalty/wallet", headers={"X-User-Id": str(c1_id)})
    assert w_resp.status_code == 200
    wallet = w_resp.get_json()["data"]
    assert wallet["coin_balance"] == 100
    assert wallet["tier"] == "BRONZE"
    assert wallet["newly_provisioned"] is True

    # Earn 400 coins on Rs 8000 booking -> total lifetime 500 -> upgrades to SILVER + issues TIER_UPGRADE voucher
    earn_resp = client.post(
        "/api/loyalty/earn",
        headers={"X-User-Id": str(c1_id)},
        json={"invoice_amount_inr": "8000.00", "reference_booking_id": "BK-LOY-1"},
    )
    assert earn_resp.status_code == 201
    earn_data = earn_resp.get_json()["data"]
    assert earn_data["earned_coins"] == 400
    assert earn_data["multiplier_applied"] == 1.0
    assert earn_data["tier_upgraded"] is True
    assert earn_data["new_tier"] == "SILVER"
    assert len(earn_data["issued_vouchers"]) == 1
    silver_voucher = earn_data["issued_vouchers"][0]["voucher_code"]

    # Duplicate booking earn rejected -> 409
    dup_earn = client.post(
        "/api/loyalty/earn",
        headers={"X-User-Id": str(c1_id)},
        json={"invoice_amount_inr": "8000.00", "reference_booking_id": "BK-LOY-1"},
    )
    assert dup_earn.status_code == 409

    # Subsequent earn applies Silver 1.25x multiplier (Rs 2000 -> 100 base * 1.25 = 125 coins)
    silver_earn = client.post(
        "/api/loyalty/earn",
        headers={"X-User-Id": str(c1_id)},
        json={"invoice_amount_inr": "2000.00", "reference_booking_id": "BK-LOY-2"},
    )
    assert silver_earn.status_code == 201
    assert silver_earn.get_json()["data"]["earned_coins"] == 125
    assert silver_earn.get_json()["data"]["multiplier_applied"] == 1.25

    # Preview & enforce 20% redemption cap on Rs 1000 invoice (max 200 coins)
    over_cap = client.post(
        "/api/loyalty/redeem",
        headers={"X-User-Id": str(c1_id)},
        json={"invoice_amount_inr": "1000.00", "coins_to_redeem": 250, "reference_booking_id": "BK-LOY-3"},
    )
    assert over_cap.status_code == 400

    # Valid redemption stacking 200 coins + Silver Rs 100 voucher on Rs 1000 invoice
    preview = client.post(
        "/api/loyalty/redeem/preview",
        headers={"X-User-Id": str(c1_id)},
        json={"invoice_amount_inr": "1000.00", "coins_to_redeem": 200, "voucher_code": silver_voucher},
    )
    assert preview.status_code == 200
    assert preview.get_json()["data"]["net_payable_inr"] == 700.0

    redeem = client.post(
        "/api/loyalty/redeem",
        headers={"X-User-Id": str(c1_id)},
        json={
            "invoice_amount_inr": "1000.00",
            "coins_to_redeem": 200,
            "voucher_code": silver_voucher,
            "reference_booking_id": "BK-LOY-3",
        },
    )
    assert redeem.status_code == 200
    red_data = redeem.get_json()["data"]
    assert red_data["coins_redeemed"] == 200
    assert red_data["voucher_discount_inr"] == 100.0
    assert red_data["net_payable_inr"] == 700.0
    assert red_data["remaining_coin_balance"] == 425

    # Re-using redeemed voucher rejected -> 409
    reuse = client.post(
        "/api/loyalty/redeem",
        headers={"X-User-Id": str(c1_id)},
        json={"invoice_amount_inr": "1000.00", "coins_to_redeem": 0, "voucher_code": silver_voucher},
    )
    assert reuse.status_code == 409


def test_referral_flow_self_referral_block_and_birthday_gift(loyalty_app):
    with loyalty_app.app_context():
        c1_id, c2_id, _t1_id, _a1_id = _seed_users()

    client = loyalty_app.test_client()

    c1_wallet = client.get("/api/loyalty/wallet", headers={"X-User-Id": str(c1_id)}).get_json()["data"]
    c1_code = c1_wallet["referral_code"]

    # Self-referral blocked -> 400
    self_ref = client.post(
        "/api/loyalty/referrals/apply",
        headers={"X-User-Id": str(c1_id)},
        json={"referral_code": c1_code},
    )
    assert self_ref.status_code == 400

    # Customer 2 applies Customer 1's code -> REGISTERED
    apply_resp = client.post(
        "/api/loyalty/referrals/apply",
        headers={"X-User-Id": str(c2_id)},
        json={"referral_code": c1_code},
    )
    assert apply_resp.status_code == 201
    assert apply_resp.get_json()["data"]["status"] == "REGISTERED"

    # Duplicate referral by Customer 2 blocked -> 409
    dup_ref = client.post(
        "/api/loyalty/referrals/apply",
        headers={"X-User-Id": str(c2_id)},
        json={"referral_code": c1_code},
    )
    assert dup_ref.status_code == 409

    # Customer 2 completes first booking earn -> referral auto-rewards both!
    earn_c2 = client.post(
        "/api/loyalty/earn",
        headers={"X-User-Id": str(c2_id)},
        json={"invoice_amount_inr": "1000.00", "reference_booking_id": "BK-REF-1"},
    )
    assert earn_c2.status_code == 201
    ref_rewarded = earn_c2.get_json()["data"]["referral_rewarded"]
    assert ref_rewarded["status"] == "REWARDED"
    assert ref_rewarded["referrer_bonus_coins"] == 150
    assert ref_rewarded["referee_bonus_coins"] == 100

    # Check updated balances: c1 = 100 + 150 = 250, c2 = 100 + 50 + 100 = 250
    c1_after = client.get("/api/loyalty/wallet", headers={"X-User-Id": str(c1_id)}).get_json()["data"]
    c2_after = client.get("/api/loyalty/wallet", headers={"X-User-Id": str(c2_id)}).get_json()["data"]
    assert c1_after["coin_balance"] == 250
    assert c2_after["coin_balance"] == 250

    # Birthday gift flow
    current_month = datetime.now(timezone.utc).month
    pref = client.patch(
        "/api/loyalty/wallet/preferences",
        headers={"X-User-Id": str(c1_id)},
        json={"birth_month": current_month},
    )
    assert pref.status_code == 200

    bday = client.post("/api/loyalty/birthday-gift", headers={"X-User-Id": str(c1_id)}, json={})
    assert bday.status_code == 201
    assert bday.get_json()["data"]["birthday_voucher"]["voucher_type"] == "BIRTHDAY"
    assert bday.get_json()["data"]["wallet"]["coin_balance"] == 350

    # Second birthday claim in same calendar year blocked -> 409
    bday_dup = client.post("/api/loyalty/birthday-gift", headers={"X-User-Id": str(c1_id)}, json={})
    assert bday_dup.status_code == 409


def test_rbac_idor_and_admin_expiry_analytics(loyalty_app):
    with loyalty_app.app_context():
        c1_id, c2_id, t1_id, a1_id = _seed_users()

    client = loyalty_app.test_client()

    # Unauthenticated -> 401
    assert client.get("/api/loyalty/wallet").status_code == 401

    # Technician -> 403
    assert client.get("/api/loyalty/wallet", headers={"X-User-Id": str(t1_id)}).status_code == 403
    assert client.post("/api/loyalty/earn", headers={"X-User-Id": str(t1_id)}, json={}).status_code == 403

    # Provision C1 wallet and earn Silver voucher
    client.post(
        "/api/loyalty/earn",
        headers={"X-User-Id": str(c1_id)},
        json={"invoice_amount_inr": "8000.00", "reference_booking_id": "BK-IDOR-1"},
    )
    c1_vouchers = client.get("/api/loyalty/vouchers", headers={"X-User-Id": str(c1_id)}).get_json()["data"]["vouchers"]
    c1_vcode = c1_vouchers[0]["voucher_code"]

    # IDOR checks: C2 cannot read C1 wallet/ledger/vouchers or redeem C1's voucher
    assert client.get(f"/api/loyalty/wallet?customer_id={c1_id}", headers={"X-User-Id": str(c2_id)}).status_code == 403
    assert client.get(f"/api/loyalty/ledger?customer_id={c1_id}", headers={"X-User-Id": str(c2_id)}).status_code == 403
    assert client.get(f"/api/loyalty/vouchers?customer_id={c1_id}", headers={"X-User-Id": str(c2_id)}).status_code == 403
    assert client.post(
        "/api/loyalty/redeem",
        headers={"X-User-Id": str(c2_id)},
        json={"invoice_amount_inr": "1000.00", "coins_to_redeem": 0, "voucher_code": c1_vcode},
    ).status_code == 403

    # Customer cannot hit admin endpoints -> 403
    assert client.get("/api/loyalty/analytics/overview", headers={"X-User-Id": str(c1_id)}).status_code == 403
    assert client.post(
        "/api/loyalty/admin/adjust",
        headers={"X-User-Id": str(c1_id)},
        json={"customer_id": c1_id, "delta_coins": 50},
    ).status_code == 403

    # Admin adjusts C2 wallet & runs FIFO expiry sweep
    adj = client.post(
        "/api/loyalty/admin/adjust",
        headers={"X-User-Id": str(a1_id)},
        json={"customer_id": c2_id, "delta_coins": 50, "description": "Goodwill credit"},
    )
    assert adj.status_code == 200
    assert adj.get_json()["data"]["wallet"]["coin_balance"] == 150

    # Set C2's signup bonus to expire yesterday and run sweep
    with loyalty_app.app_context():
        c2_wallet = LoyaltyWallet.query.filter_by(customer_id=c2_id).first()
        signup_txn = CoinLedgerTransaction.query.filter_by(wallet_id=c2_wallet.id, txn_type="SIGNUP_BONUS").first()
        signup_txn.expires_on = date.today() - timedelta(days=1)
        db.session.commit()

    exp = client.post("/api/loyalty/admin/expire", headers={"X-User-Id": str(a1_id)}, json={})
    assert exp.status_code == 200
    assert exp.get_json()["data"]["total_expired_coins"] == 100

    # Re-running expiry sweep is idempotent -> 0 additional expired coins
    exp2 = client.post("/api/loyalty/admin/expire", headers={"X-User-Id": str(a1_id)}, json={})
    assert exp2.status_code == 200
    assert exp2.get_json()["data"]["total_expired_coins"] == 0

    ov = client.get("/api/loyalty/analytics/overview", headers={"X-User-Id": str(a1_id)})
    assert ov.status_code == 200
    ov_data = ov.get_json()["data"]
    assert ov_data["total_wallets"] == 2
    assert ov_data["total_expired_coins"] == 100
