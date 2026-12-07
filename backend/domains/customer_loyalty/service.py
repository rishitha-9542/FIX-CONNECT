"""
FIXCONNECT - Customer Loyalty Domain Service Layer
Handles wallets, coin ledger transactions, tier upgrades, invoice redemptions,
referrals, birthday gifts, coin expiry sweeps, and admin analytics.
"""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import secrets

from backend.extensions import db
from backend.models import Booking, User
from backend.domains.customer_loyalty.loyalty_engine import (
    BIRTHDAY_BONUS_COINS,
    BIRTHDAY_VOUCHER_DISCOUNT_INR,
    BIRTHDAY_VOUCHER_MIN_ORDER_INR,
    BIRTHDAY_VOUCHER_VALID_DAYS,
    COIN_VALIDITY_DAYS,
    LoyaltyEngine,
    REFEREE_BONUS_COINS,
    REFERRER_BONUS_COINS,
    SIGNUP_BONUS_COINS,
    TIER_MULTIPLIERS,
    TIER_ORDER,
    TIER_THRESHOLDS,
    TIER_UPGRADE_VOUCHERS,
)
from backend.domains.customer_loyalty.models import (
    CoinLedgerTransaction,
    LoyaltyWallet,
    ReferralAttribution,
    RewardVoucher,
)
from backend.domains.customer_loyalty.validators import (
    LoyaltyConflictError,
    LoyaltyNotFoundError,
    LoyaltyPermissionError,
    LoyaltyValidationError,
    parse_int,
    parse_iso_date_optional,
    parse_money,
    today_utc,
    validate_birth_month,
    validate_booking_ref,
    validate_referral_code,
    validate_txn_type,
    validate_voucher_code,
    validate_voucher_status,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _gen_ref(prefix: str) -> str:
    return f"{prefix}-{_utcnow().strftime('%Y%m%d')}-{secrets.token_hex(4).upper()}"


def _gen_referral_code(customer_id: int) -> str:
    return f"FIX{customer_id:04d}{secrets.token_hex(2).upper()}"


class CustomerLoyaltyService:
    """Transactional business service for the customer_loyalty domain."""

    @staticmethod
    def _resolve_target_customer_id(actor: User, requested_customer_id=None) -> int:
        if actor.role not in ('CUSTOMER', 'ADMIN'):
            raise LoyaltyPermissionError("Access forbidden: role is not authorized for loyalty operations.")

        if requested_customer_id is not None and str(requested_customer_id).strip() != '':
            parsed_id = parse_int(requested_customer_id, 'customer_id', min_val=1, allow_zero=False)
        else:
            parsed_id = None

        if actor.role == 'CUSTOMER':
            if parsed_id is not None and parsed_id != actor.id:
                raise LoyaltyPermissionError("Access forbidden: customers can only access their own loyalty wallet.")
            return actor.id

        # ADMIN
        target_id = parsed_id if parsed_id is not None else actor.id
        target_user = db.session.get(User, target_id)
        if not target_user:
            raise LoyaltyNotFoundError(f"Customer user {target_id} not found.")
        return target_user.id

    @staticmethod
    def _get_or_create_wallet_row(customer_id: int) -> tuple[LoyaltyWallet, bool]:
        wallet = LoyaltyWallet.query.filter_by(customer_id=customer_id).first()
        if wallet is not None:
            return wallet, False

        referral_code = _gen_referral_code(customer_id)
        while LoyaltyWallet.query.filter_by(referral_code=referral_code).first() is not None:
            referral_code = _gen_referral_code(customer_id)

        wallet = LoyaltyWallet(
            customer_id=customer_id,
            coin_balance=SIGNUP_BONUS_COINS,
            lifetime_earned_coins=SIGNUP_BONUS_COINS,
            tier=LoyaltyEngine.resolve_tier(SIGNUP_BONUS_COINS),
            referral_code=referral_code,
            active=True,
        )
        db.session.add(wallet)
        db.session.flush()

        txn = CoinLedgerTransaction(
            txn_ref=_gen_ref('LOY-TXN'),
            wallet_id=wallet.id,
            txn_type='SIGNUP_BONUS',
            delta_coins=SIGNUP_BONUS_COINS,
            balance_after=SIGNUP_BONUS_COINS,
            description='Welcome signup bonus coins',
            expires_on=today_utc() + timedelta(days=COIN_VALIDITY_DAYS),
        )
        db.session.add(txn)
        db.session.flush()
        return wallet, True

    @staticmethod
    def _assert_wallet_active(wallet: LoyaltyWallet) -> None:
        if not wallet.active:
            raise LoyaltyConflictError("Loyalty wallet is inactive.")

    @staticmethod
    def _refresh_expired_vouchers(wallet_id: int, as_of: date | None = None) -> None:
        cutoff = as_of or today_utc()
        stale = RewardVoucher.query.filter(
            RewardVoucher.wallet_id == wallet_id,
            RewardVoucher.status == 'ISSUED',
            RewardVoucher.valid_until < cutoff,
        ).all()
        for voucher in stale:
            voucher.status = 'EXPIRED'

    @staticmethod
    def _credit_coins_and_check_tier(
        wallet: LoyaltyWallet,
        coins: int,
        txn_type: str,
        description: str,
        reference_booking_id: str | None = None,
        count_towards_lifetime: bool = True,
        expires_on: date | None = None,
    ) -> tuple[CoinLedgerTransaction, list[RewardVoucher], bool]:
        old_tier = wallet.tier
        wallet.coin_balance = int(wallet.coin_balance or 0) + coins
        if count_towards_lifetime and coins > 0:
            wallet.lifetime_earned_coins = int(wallet.lifetime_earned_coins or 0) + coins

        txn = CoinLedgerTransaction(
            txn_ref=_gen_ref('LOY-TXN'),
            wallet_id=wallet.id,
            txn_type=txn_type,
            delta_coins=coins,
            balance_after=wallet.coin_balance,
            reference_booking_id=reference_booking_id,
            description=description,
            expires_on=expires_on if expires_on is not None else (
                today_utc() + timedelta(days=COIN_VALIDITY_DAYS) if coins > 0 else None
            ),
        )
        db.session.add(txn)

        issued_vouchers: list[RewardVoucher] = []
        new_tier = LoyaltyEngine.resolve_tier(wallet.lifetime_earned_coins)
        tier_upgraded = False
        old_idx = TIER_ORDER.index(old_tier)
        new_idx = TIER_ORDER.index(new_tier)
        if new_idx > old_idx:
            tier_upgraded = True
            wallet.tier = new_tier
            for tier_idx in range(old_idx + 1, new_idx + 1):
                reached_tier = TIER_ORDER[tier_idx]
                spec = TIER_UPGRADE_VOUCHERS.get(reached_tier)
                if spec:
                    voucher = RewardVoucher(
                        voucher_code=f"TIER-{reached_tier[:3]}-{secrets.token_hex(3).upper()}",
                        wallet_id=wallet.id,
                        voucher_type='TIER_UPGRADE',
                        discount_inr=spec['discount_inr'],
                        min_order_inr=spec['min_order_inr'],
                        valid_until=today_utc() + timedelta(days=spec['valid_days']),
                        status='ISSUED',
                    )
                    db.session.add(voucher)
                    issued_vouchers.append(voucher)

        db.session.flush()
        return txn, issued_vouchers, tier_upgraded

    @staticmethod
    def _reward_qualified_referral(referral: ReferralAttribution) -> dict:
        if referral.status == 'REWARDED':
            raise LoyaltyConflictError("Referral has already been rewarded.")
        if referral.status == 'REJECTED_SELF':
            raise LoyaltyConflictError("Self-referral cannot be qualified.")

        referrer_wallet, _ = CustomerLoyaltyService._get_or_create_wallet_row(referral.referrer_customer_id)
        referee_wallet, _ = CustomerLoyaltyService._get_or_create_wallet_row(referral.referee_customer_id)

        CustomerLoyaltyService._credit_coins_and_check_tier(
            wallet=referrer_wallet,
            coins=REFERRER_BONUS_COINS,
            txn_type='REFERRAL_REWARD',
            description=f"Referral bonus for inviting customer #{referral.referee_customer_id}",
        )
        CustomerLoyaltyService._credit_coins_and_check_tier(
            wallet=referee_wallet,
            coins=REFEREE_BONUS_COINS,
            txn_type='REFERRAL_REWARD',
            description=f"Welcome referral reward using code {referral.referral_code_used}",
        )

        referral.status = 'REWARDED'
        referral.referrer_bonus_coins = REFERRER_BONUS_COINS
        referral.referee_bonus_coins = REFEREE_BONUS_COINS
        referral.qualified_at = _utcnow()
        db.session.flush()
        return referral.to_dict()

    @staticmethod
    def _serialize_wallet_summary(wallet: LoyaltyWallet) -> dict:
        data = wallet.to_dict()
        progress = LoyaltyEngine.compute_tier_progress(wallet.lifetime_earned_coins)
        coin_val = LoyaltyEngine.coin_value_inr()
        data['coin_value_inr'] = float(coin_val)
        data['coin_balance_inr'] = float((Decimal(wallet.coin_balance) * coin_val).quantize(Decimal('0.01')))
        data['max_redemption_pct_per_invoice'] = float(LoyaltyEngine.max_redemption_pct())
        data['tier_multiplier'] = progress['multiplier']
        data['tier_progress'] = progress
        data['tier_multipliers'] = {k: float(v) for k, v in TIER_MULTIPLIERS.items()}
        data['tier_thresholds'] = dict(TIER_THRESHOLDS)
        return data

    @staticmethod
    def get_wallet(actor: User, customer_id=None) -> dict:
        target_id = CustomerLoyaltyService._resolve_target_customer_id(actor, customer_id)
        wallet, created = CustomerLoyaltyService._get_or_create_wallet_row(target_id)
        CustomerLoyaltyService._refresh_expired_vouchers(wallet.id)
        db.session.commit()
        summary = CustomerLoyaltyService._serialize_wallet_summary(wallet)
        summary['newly_provisioned'] = created
        return summary

    @staticmethod
    def update_preferences(actor: User, payload: dict) -> dict:
        target_id = CustomerLoyaltyService._resolve_target_customer_id(actor, payload.get('customer_id'))
        birth_month = validate_birth_month(payload.get('birth_month'))
        wallet, _ = CustomerLoyaltyService._get_or_create_wallet_row(target_id)
        CustomerLoyaltyService._assert_wallet_active(wallet)
        wallet.birth_month = birth_month
        db.session.commit()
        return CustomerLoyaltyService._serialize_wallet_summary(wallet)

    @staticmethod
    def get_ledger(actor: User, customer_id=None, txn_type: str | None = None, limit: int = 50) -> dict:
        target_id = CustomerLoyaltyService._resolve_target_customer_id(actor, customer_id)
        norm_type = validate_txn_type(txn_type)
        capped_limit = parse_int(limit, 'limit', min_val=1, max_val=200, allow_zero=False) if limit is not None else 50

        wallet, _ = CustomerLoyaltyService._get_or_create_wallet_row(target_id)
        db.session.commit()

        query = CoinLedgerTransaction.query.filter_by(wallet_id=wallet.id)
        if norm_type:
            query = query.filter_by(txn_type=norm_type)
        rows = query.order_by(CoinLedgerTransaction.id.desc()).limit(capped_limit).all()
        return {
            'wallet': CustomerLoyaltyService._serialize_wallet_summary(wallet),
            'transactions': [r.to_dict() for r in rows],
            'count': len(rows),
        }

    @staticmethod
    def earn_booking_coins(actor: User, payload: dict) -> dict:
        target_id = CustomerLoyaltyService._resolve_target_customer_id(actor, payload.get('customer_id'))
        invoice_amount_inr = parse_money(payload.get('invoice_amount_inr'), 'invoice_amount_inr', min_val=Decimal('1.00'))
        booking_ref = validate_booking_ref(payload.get('reference_booking_id'), required=True)

        booking = db.session.get(Booking, booking_ref)
        if booking is not None and booking.customer and booking.customer.user_id != target_id:
            if actor.role != 'ADMIN':
                raise LoyaltyPermissionError("Access forbidden: booking belongs to another customer.")

        wallet, _ = CustomerLoyaltyService._get_or_create_wallet_row(target_id)
        CustomerLoyaltyService._assert_wallet_active(wallet)

        dup = CoinLedgerTransaction.query.filter_by(
            wallet_id=wallet.id,
            txn_type='BOOKING_EARN',
            reference_booking_id=booking_ref,
        ).first()
        if dup is not None:
            raise LoyaltyConflictError(f"Booking '{booking_ref}' has already earned loyalty coins.")

        calc = LoyaltyEngine.calculate_booking_earn(invoice_amount_inr, wallet.tier)
        old_tier = wallet.tier
        txn, issued_vouchers, tier_upgraded = CustomerLoyaltyService._credit_coins_and_check_tier(
            wallet=wallet,
            coins=calc['earned_coins'],
            txn_type='BOOKING_EARN',
            description=f"Earned {calc['earned_coins']} coins ({calc['tier']} {calc['multiplier']}x) on booking {booking_ref}",
            reference_booking_id=booking_ref,
        )

        # Auto-qualify pending referral on customer's first completed booking earn
        referral_rewarded = None
        pending_ref = ReferralAttribution.query.filter_by(
            referee_customer_id=target_id,
            status='REGISTERED',
        ).first()
        if pending_ref is not None:
            referral_rewarded = CustomerLoyaltyService._reward_qualified_referral(pending_ref)

        db.session.commit()
        return {
            'transaction': txn.to_dict(),
            'earned_coins': calc['earned_coins'],
            'base_coins': calc['base_coins'],
            'multiplier_applied': float(calc['multiplier']),
            'previous_tier': old_tier,
            'new_tier': wallet.tier,
            'tier_upgraded': tier_upgraded,
            'issued_vouchers': [v.to_dict() for v in issued_vouchers],
            'referral_rewarded': referral_rewarded,
            'wallet': CustomerLoyaltyService._serialize_wallet_summary(wallet),
        }

    @staticmethod
    def _evaluate_redemption_internal(
        wallet: LoyaltyWallet,
        invoice_amount_inr: Decimal,
        coins_to_redeem: int,
        voucher_code: str | None,
    ) -> tuple[dict, RewardVoucher | None]:
        CustomerLoyaltyService._refresh_expired_vouchers(wallet.id)

        if coins_to_redeem == 0 and not voucher_code:
            raise LoyaltyValidationError("Provide coins_to_redeem > 0 or a valid voucher_code.")

        voucher = None
        voucher_discount = Decimal('0.00')
        if voucher_code:
            norm_vcode = validate_voucher_code(voucher_code)
            voucher = RewardVoucher.query.filter_by(voucher_code=norm_vcode).first()
            if voucher is None:
                raise LoyaltyNotFoundError(f"Voucher '{norm_vcode}' not found.")
            if voucher.wallet_id != wallet.id:
                raise LoyaltyPermissionError("Access forbidden: voucher belongs to another customer's wallet.")
            if voucher.status == 'REDEEMED':
                raise LoyaltyConflictError(f"Voucher '{norm_vcode}' has already been redeemed.")
            if voucher.status == 'EXPIRED' or voucher.valid_until < today_utc():
                voucher.status = 'EXPIRED'
                db.session.commit()
                raise LoyaltyConflictError(f"Voucher '{norm_vcode}' has expired.")
            voucher_discount = LoyaltyEngine.calculate_voucher_discount(
                invoice_amount_inr=invoice_amount_inr,
                voucher_discount_inr=Decimal(str(voucher.discount_inr)),
                min_order_inr=Decimal(str(voucher.min_order_inr)),
            )

        breakdown = LoyaltyEngine.calculate_redemption(
            invoice_amount_inr=invoice_amount_inr,
            wallet_balance=wallet.coin_balance,
            requested_coins=coins_to_redeem,
            voucher_discount_inr=voucher_discount,
            enforce_cap=True,
        )
        return breakdown, voucher

    @staticmethod
    def preview_redemption(actor: User, payload: dict) -> dict:
        target_id = CustomerLoyaltyService._resolve_target_customer_id(actor, payload.get('customer_id'))
        invoice_amount_inr = parse_money(payload.get('invoice_amount_inr'), 'invoice_amount_inr', min_val=Decimal('1.00'))
        raw_coins = payload.get('coins_to_redeem', 0)
        coins_to_redeem = parse_int(raw_coins, 'coins_to_redeem', min_val=0, allow_zero=True)
        voucher_code = payload.get('voucher_code')

        wallet, _ = CustomerLoyaltyService._get_or_create_wallet_row(target_id)
        CustomerLoyaltyService._assert_wallet_active(wallet)

        breakdown, voucher = CustomerLoyaltyService._evaluate_redemption_internal(
            wallet=wallet,
            invoice_amount_inr=invoice_amount_inr,
            coins_to_redeem=coins_to_redeem,
            voucher_code=voucher_code,
        )
        db.session.rollback()
        return {
            'preview': True,
            'original_invoice_inr': float(breakdown['original_invoice_inr']),
            'max_allowed_coins': breakdown['max_allowed_coins'],
            'max_coin_discount_inr': float(breakdown['max_coin_discount_inr']),
            'coins_redeemed': breakdown['coins_redeemed'],
            'coin_discount_inr': float(breakdown['coin_discount_inr']),
            'voucher_code': voucher.voucher_code if voucher else None,
            'voucher_discount_inr': float(breakdown['voucher_discount_inr']),
            'total_discount_inr': float(breakdown['total_discount_inr']),
            'net_payable_inr': float(breakdown['net_payable_inr']),
            'projected_remaining_coins': breakdown['remaining_coin_balance'],
        }

    @staticmethod
    def redeem_on_invoice(actor: User, payload: dict) -> dict:
        target_id = CustomerLoyaltyService._resolve_target_customer_id(actor, payload.get('customer_id'))
        invoice_amount_inr = parse_money(payload.get('invoice_amount_inr'), 'invoice_amount_inr', min_val=Decimal('1.00'))
        raw_coins = payload.get('coins_to_redeem', 0)
        coins_to_redeem = parse_int(raw_coins, 'coins_to_redeem', min_val=0, allow_zero=True)
        voucher_code = payload.get('voucher_code')
        booking_ref = validate_booking_ref(payload.get('reference_booking_id'), required=False)

        wallet, _ = CustomerLoyaltyService._get_or_create_wallet_row(target_id)
        CustomerLoyaltyService._assert_wallet_active(wallet)

        breakdown, voucher = CustomerLoyaltyService._evaluate_redemption_internal(
            wallet=wallet,
            invoice_amount_inr=invoice_amount_inr,
            coins_to_redeem=coins_to_redeem,
            voucher_code=voucher_code,
        )

        txn = None
        if breakdown['coins_redeemed'] > 0:
            wallet.coin_balance = breakdown['remaining_coin_balance']
            txn = CoinLedgerTransaction(
                txn_ref=_gen_ref('LOY-RED'),
                wallet_id=wallet.id,
                txn_type='INVOICE_REDEEM',
                delta_coins=-breakdown['coins_redeemed'],
                balance_after=wallet.coin_balance,
                reference_booking_id=booking_ref,
                description=f"Redeemed {breakdown['coins_redeemed']} coins (Rs {breakdown['coin_discount_inr']}) on invoice",
            )
            db.session.add(txn)

        if voucher is not None:
            voucher.status = 'REDEEMED'
            voucher.redeemed_booking_id = booking_ref

        db.session.commit()
        return {
            'original_invoice_inr': float(breakdown['original_invoice_inr']),
            'max_allowed_coins': breakdown['max_allowed_coins'],
            'max_coin_discount_inr': float(breakdown['max_coin_discount_inr']),
            'coins_redeemed': breakdown['coins_redeemed'],
            'coin_discount_inr': float(breakdown['coin_discount_inr']),
            'voucher_code': voucher.voucher_code if voucher else None,
            'voucher_discount_inr': float(breakdown['voucher_discount_inr']),
            'total_discount_inr': float(breakdown['total_discount_inr']),
            'net_payable_inr': float(breakdown['net_payable_inr']),
            'remaining_coin_balance': wallet.coin_balance,
            'transaction': txn.to_dict() if txn else None,
            'voucher': voucher.to_dict() if voucher else None,
            'wallet': CustomerLoyaltyService._serialize_wallet_summary(wallet),
        }

    @staticmethod
    def apply_referral(actor: User, payload: dict) -> dict:
        referee_id = CustomerLoyaltyService._resolve_target_customer_id(
            actor,
            payload.get('referee_customer_id') or payload.get('customer_id'),
        )
        code = validate_referral_code(payload.get('referral_code'))

        referrer_wallet = LoyaltyWallet.query.filter_by(referral_code=code).first()
        if referrer_wallet is None:
            raise LoyaltyNotFoundError(f"Referral code '{code}' does not exist.")
        if referrer_wallet.customer_id == referee_id:
            raise LoyaltyValidationError("Self-referral is not allowed.")

        existing = ReferralAttribution.query.filter_by(referee_customer_id=referee_id).first()
        if existing is not None:
            raise LoyaltyConflictError("A referral attribution is already registered for this customer.")

        referee_wallet, _ = CustomerLoyaltyService._get_or_create_wallet_row(referee_id)
        CustomerLoyaltyService._assert_wallet_active(referee_wallet)

        referral = ReferralAttribution(
            referral_ref=_gen_ref('LOY-REF'),
            referrer_customer_id=referrer_wallet.customer_id,
            referee_customer_id=referee_id,
            referral_code_used=code,
            status='REGISTERED',
        )
        db.session.add(referral)
        db.session.commit()
        return referral.to_dict()

    @staticmethod
    def list_referrals(actor: User, customer_id=None) -> dict:
        if actor.role == 'ADMIN' and not customer_id:
            rows = ReferralAttribution.query.order_by(ReferralAttribution.id.desc()).all()
            return {'referrals': [r.to_dict() for r in rows], 'count': len(rows)}

        target_id = CustomerLoyaltyService._resolve_target_customer_id(actor, customer_id)
        sent = ReferralAttribution.query.filter_by(referrer_customer_id=target_id).order_by(
            ReferralAttribution.id.desc()
        ).all()
        received = ReferralAttribution.query.filter_by(referee_customer_id=target_id).first()
        return {
            'sent_referrals': [r.to_dict() for r in sent],
            'received_referral': received.to_dict() if received else None,
            'sent_count': len(sent),
        }

    @staticmethod
    def qualify_referral(actor: User, referral_id: int) -> dict:
        if actor.role != 'ADMIN':
            raise LoyaltyPermissionError("Only administrators can manually qualify referrals.")
        referral = db.session.get(ReferralAttribution, referral_id)
        if referral is None:
            raise LoyaltyNotFoundError(f"Referral {referral_id} not found.")
        res = CustomerLoyaltyService._reward_qualified_referral(referral)
        db.session.commit()
        return res

    @staticmethod
    def list_vouchers(actor: User, customer_id=None, status: str | None = None) -> dict:
        target_id = CustomerLoyaltyService._resolve_target_customer_id(actor, customer_id)
        norm_status = validate_voucher_status(status)
        wallet, _ = CustomerLoyaltyService._get_or_create_wallet_row(target_id)
        CustomerLoyaltyService._refresh_expired_vouchers(wallet.id)
        db.session.commit()

        query = RewardVoucher.query.filter_by(wallet_id=wallet.id)
        if norm_status:
            query = query.filter_by(status=norm_status)
        rows = query.order_by(RewardVoucher.id.desc()).all()
        return {'vouchers': [v.to_dict() for v in rows], 'count': len(rows)}

    @staticmethod
    def claim_birthday_gift(actor: User, payload: dict | None = None) -> dict:
        payload = payload or {}
        target_id = CustomerLoyaltyService._resolve_target_customer_id(actor, payload.get('customer_id'))
        wallet, _ = CustomerLoyaltyService._get_or_create_wallet_row(target_id)
        CustomerLoyaltyService._assert_wallet_active(wallet)

        if wallet.birth_month is None:
            raise LoyaltyValidationError("Set your birth_month on your wallet before claiming your birthday gift.")

        today = today_utc()
        if wallet.birth_month != today.month:
            raise LoyaltyValidationError(
                f"Birthday gift is only available during birth month {wallet.birth_month}."
            )

        year_start = datetime(today.year, 1, 1)
        already_claimed = CoinLedgerTransaction.query.filter(
            CoinLedgerTransaction.wallet_id == wallet.id,
            CoinLedgerTransaction.txn_type == 'BIRTHDAY_GIFT',
            CoinLedgerTransaction.created_at >= year_start,
        ).first()
        if already_claimed is not None:
            raise LoyaltyConflictError(f"Birthday gift already claimed for {today.year}.")

        txn, upgrade_vouchers, tier_upgraded = CustomerLoyaltyService._credit_coins_and_check_tier(
            wallet=wallet,
            coins=BIRTHDAY_BONUS_COINS,
            txn_type='BIRTHDAY_GIFT',
            description=f"Happy Birthday {today.year}! Bonus {BIRTHDAY_BONUS_COINS} coins",
        )
        bday_voucher = RewardVoucher(
            voucher_code=f"BDAY-{today.year}-{secrets.token_hex(3).upper()}",
            wallet_id=wallet.id,
            voucher_type='BIRTHDAY',
            discount_inr=BIRTHDAY_VOUCHER_DISCOUNT_INR,
            min_order_inr=BIRTHDAY_VOUCHER_MIN_ORDER_INR,
            valid_until=today + timedelta(days=BIRTHDAY_VOUCHER_VALID_DAYS),
            status='ISSUED',
        )
        db.session.add(bday_voucher)
        db.session.commit()

        return {
            'transaction': txn.to_dict(),
            'birthday_voucher': bday_voucher.to_dict(),
            'tier_upgraded': tier_upgraded,
            'tier_upgrade_vouchers': [v.to_dict() for v in upgrade_vouchers],
            'wallet': CustomerLoyaltyService._serialize_wallet_summary(wallet),
        }

    @staticmethod
    def admin_adjust_coins(actor: User, payload: dict) -> dict:
        if actor.role != 'ADMIN':
            raise LoyaltyPermissionError("Only administrators can adjust customer coin balances.")
        customer_id = parse_int(payload.get('customer_id'), 'customer_id', min_val=1, allow_zero=False)
        target_user = db.session.get(User, customer_id)
        if not target_user:
            raise LoyaltyNotFoundError(f"Customer user {customer_id} not found.")

        delta = parse_int(payload.get('delta_coins'), 'delta_coins', min_val=-100_000, max_val=100_000, allow_zero=False)
        description = str(payload.get('description') or 'Admin manual coin adjustment').strip()[:255]

        wallet, _ = CustomerLoyaltyService._get_or_create_wallet_row(customer_id)
        projected = int(wallet.coin_balance or 0) + delta
        if projected < 0:
            raise LoyaltyConflictError(
                f"Adjustment of {delta} coins would cause negative balance ({projected})."
            )

        if delta > 0:
            txn, issued_vouchers, tier_upgraded = CustomerLoyaltyService._credit_coins_and_check_tier(
                wallet=wallet,
                coins=delta,
                txn_type='ADMIN_ADJUST',
                description=description,
            )
        else:
            wallet.coin_balance = projected
            txn = CoinLedgerTransaction(
                txn_ref=_gen_ref('LOY-ADJ'),
                wallet_id=wallet.id,
                txn_type='ADMIN_ADJUST',
                delta_coins=delta,
                balance_after=wallet.coin_balance,
                description=description,
            )
            db.session.add(txn)
            issued_vouchers = []
            tier_upgraded = False

        db.session.commit()
        return {
            'transaction': txn.to_dict(),
            'tier_upgraded': tier_upgraded,
            'issued_vouchers': [v.to_dict() for v in issued_vouchers],
            'wallet': CustomerLoyaltyService._serialize_wallet_summary(wallet),
        }

    @staticmethod
    def expire_stale_coins(actor: User, as_of_raw=None) -> dict:
        if actor.role != 'ADMIN':
            raise LoyaltyPermissionError("Only administrators can run coin expiry sweeps.")
        as_of = parse_iso_date_optional(as_of_raw, 'as_of_date') or today_utc()

        wallets = LoyaltyWallet.query.filter_by(active=True).all()
        expired_wallets = 0
        total_expired_coins = 0

        for wallet in wallets:
            CustomerLoyaltyService._refresh_expired_vouchers(wallet.id, as_of=as_of)
            txns = CoinLedgerTransaction.query.filter_by(wallet_id=wallet.id).all()
            expired_credits = sum(
                t.delta_coins for t in txns
                if t.delta_coins > 0 and t.expires_on is not None and t.expires_on <= as_of
            )
            total_debits = sum(abs(t.delta_coins) for t in txns if t.delta_coins < 0)
            unconsumed_expired = max(0, expired_credits - total_debits)
            to_expire = min(int(wallet.coin_balance or 0), unconsumed_expired)
            if to_expire > 0:
                wallet.coin_balance -= to_expire
                db.session.add(CoinLedgerTransaction(
                    txn_ref=_gen_ref('LOY-EXP'),
                    wallet_id=wallet.id,
                    txn_type='COIN_EXPIRY',
                    delta_coins=-to_expire,
                    balance_after=wallet.coin_balance,
                    description=f"FIFO coin expiry sweep as of {as_of.isoformat()}",
                ))
                expired_wallets += 1
                total_expired_coins += to_expire

        db.session.commit()
        return {
            'as_of_date': as_of.isoformat(),
            'wallets_affected': expired_wallets,
            'total_expired_coins': total_expired_coins,
        }

    @staticmethod
    def analytics_overview(actor: User) -> dict:
        if actor.role != 'ADMIN':
            raise LoyaltyPermissionError("Only administrators can view loyalty analytics.")

        wallets = LoyaltyWallet.query.all()
        tier_counts = {tier: 0 for tier in TIER_ORDER}
        circulating_coins = 0
        lifetime_coins = 0
        for w in wallets:
            tier_counts[w.tier] = tier_counts.get(w.tier, 0) + 1
            circulating_coins += int(w.coin_balance or 0)
            lifetime_coins += int(w.lifetime_earned_coins or 0)

        redeemed_coins = sum(
            abs(t.delta_coins)
            for t in CoinLedgerTransaction.query.filter_by(txn_type='INVOICE_REDEEM').all()
        )
        expired_coins = sum(
            abs(t.delta_coins)
            for t in CoinLedgerTransaction.query.filter_by(txn_type='COIN_EXPIRY').all()
        )

        referrals = ReferralAttribution.query.all()
        referral_counts = {}
        for ref in referrals:
            referral_counts[ref.status] = referral_counts.get(ref.status, 0) + 1

        vouchers = RewardVoucher.query.all()
        voucher_counts = {}
        for v in vouchers:
            voucher_counts[v.status] = voucher_counts.get(v.status, 0) + 1

        return {
            'total_wallets': len(wallets),
            'active_wallets': sum(1 for w in wallets if w.active),
            'tier_distribution': tier_counts,
            'circulating_coins': circulating_coins,
            'circulating_liability_inr': float(
                (Decimal(circulating_coins) * LoyaltyEngine.coin_value_inr()).quantize(Decimal('0.01'))
            ),
            'lifetime_issued_coins': lifetime_coins,
            'total_redeemed_coins': redeemed_coins,
            'total_expired_coins': expired_coins,
            'referral_counts': referral_counts,
            'voucher_counts': voucher_counts,
        }
