"""
FIXCONNECT - Appliance Digital Passport Business Service
"""

from datetime import datetime, timezone
from decimal import Decimal
import uuid

from backend.extensions import db
from backend.models import Customer, User
from backend.domains.appliance_passport.lifecycle_engine import (
    compute_appliance_health_score,
    evaluate_ber_and_trade_in,
)
from backend.domains.appliance_passport.models import (
    ApplianceOwnershipTransfer,
    ApplianceServiceEvent,
    CustomerAppliance,
    EWasteTradeInQuote,
)
from backend.domains.appliance_passport.validators import (
    PassportNotFoundError,
    PassportPermissionError,
    PassportStateError,
    PassportValidationError,
    parse_purchase_date,
    validate_decimal_money,
    validate_event_type,
    validate_optional_pincode,
    validate_serial,
)


def _resolve_customer_id(user: User) -> int:
    if user.customer_profile is None:
        raise PassportPermissionError("Customer profile required for appliance passport operations.")
    return user.customer_profile.id


def _get_appliance_for_actor(appliance_id: int, current_user: User) -> CustomerAppliance:
    app_row = db.session.get(CustomerAppliance, appliance_id)
    if not app_row:
        raise PassportNotFoundError(f"Appliance passport {appliance_id} not found.")
    if current_user.role != 'ADMIN':
        cid = _resolve_customer_id(current_user)
        if app_row.customer_id != cid:
            raise PassportPermissionError("You are not authorized to access another customer's appliance passport.")
    return app_row


class AppliancePassportService:
    """Service layer for customer appliance digital passports, BER analysis, transfers & trade-in."""

    @staticmethod
    def register_appliance(customer_user: User, payload: dict) -> dict:
        if not isinstance(payload, dict):
            raise PassportValidationError("JSON payload required.")
        cid = _resolve_customer_id(customer_user)

        nickname = str(payload.get('nickname') or '').strip()
        category = str(payload.get('device_category') or '').strip().upper()
        brand = str(payload.get('brand') or '').strip()
        model_number = str(payload.get('model_number') or '').strip()
        if len(nickname) < 2 or not category or not brand or not model_number:
            raise PassportValidationError("nickname, device_category, brand, and model_number are required.")

        serial = validate_serial(payload.get('serial_number'))
        if CustomerAppliance.query.filter_by(serial_number=serial).first():
            raise PassportStateError(f"Serial number '{serial}' is already registered in an appliance passport.")

        p_date = parse_purchase_date(payload.get('purchase_date'))
        p_price = validate_decimal_money(payload.get('purchase_price'), 'purchase_price', Decimal('500.00'))
        warranty_months = int(payload.get('warranty_months', 12))
        energy_star = int(payload.get('energy_star_rating', 4))
        if energy_star < 1 or energy_star > 5:
            raise PassportValidationError("energy_star_rating must be between 1 and 5.")
        pincode = validate_optional_pincode(payload.get('pincode'))
        tds = int(payload['water_tds_ppm']) if payload.get('water_tds_ppm') is not None else None
        if tds is not None and (tds < 0 or tds > 10000):
            raise PassportValidationError("water_tds_ppm must be between 0 and 10000.")

        health = compute_appliance_health_score(category, p_date, water_tds_ppm=tds)
        row = CustomerAppliance(
            passport_code=f"PASS-{uuid.uuid4().hex[:8].upper()}",
            customer_id=cid,
            nickname=nickname,
            device_category=category,
            brand=brand,
            model_number=model_number,
            serial_number=serial,
            purchase_date=p_date,
            purchase_price=p_price,
            warranty_months=warranty_months,
            energy_star_rating=energy_star,
            health_score=health,
            pincode=pincode,
            water_tds_ppm=tds,
            notes=str(payload.get('notes') or '')[:1000] or None,
        )
        db.session.add(row)
        db.session.commit()
        return row.to_dict(include_history=True)

    @staticmethod
    def list_my_appliances(customer_user: User) -> list[dict]:
        cid = _resolve_customer_id(customer_user)
        rows = CustomerAppliance.query.filter_by(customer_id=cid).order_by(CustomerAppliance.id.desc()).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def get_appliance_detail(appliance_id: int, current_user: User) -> dict:
        row = _get_appliance_for_actor(appliance_id, current_user)
        return row.to_dict(include_history=True)

    @staticmethod
    def log_service_event(appliance_id: int, current_user: User, payload: dict) -> dict:
        row = _get_appliance_for_actor(appliance_id, current_user)
        if row.status != 'ACTIVE':
            raise PassportStateError(f"Cannot log service events on appliance in status '{row.status}'.")

        ev_type = validate_event_type(payload.get('event_type'))
        cost = validate_decimal_money(payload.get('repair_cost', '0.00'), 'repair_cost')
        ev_date = datetime.now(timezone.utc).date()

        row.service_count = int(row.service_count or 0) + 1
        row.cumulative_repair_spend = Decimal(str(row.cumulative_repair_spend or 0)) + cost
        row.last_serviced_on = ev_date
        new_health = compute_appliance_health_score(
            row.device_category,
            row.purchase_date,
            last_serviced_on=ev_date,
            service_count=row.service_count,
            water_tds_ppm=row.water_tds_ppm,
        )
        row.health_score = new_health

        ev = ApplianceServiceEvent(
            appliance_id=row.id,
            booking_id=str(payload.get('booking_id') or '')[:40] or None,
            event_type=ev_type,
            event_date=ev_date,
            repair_cost=cost,
            health_score_after=new_health,
            technician_notes=str(payload.get('technician_notes') or '')[:1000] or None,
            actor_user_id=current_user.id,
        )
        db.session.add(ev)
        db.session.commit()
        return {
            'appliance': row.to_dict(),
            'event': ev.to_dict(),
        }

    @staticmethod
    def evaluate_ber(appliance_id: int, current_user: User, proposed_repair_cost='0.00') -> dict:
        row = _get_appliance_for_actor(appliance_id, current_user)
        proposed = validate_decimal_money(proposed_repair_cost, 'proposed_repair_cost')
        analysis = evaluate_ber_and_trade_in(row, proposed_repair_cost=proposed)
        return {
            'passport_code': row.passport_code,
            'age_years': float(analysis['age_years']),
            'depreciated_replacement_value': float(analysis['depreciated_replacement_value']),
            'cumulative_repair_spend': float(analysis['cumulative_repair_spend']),
            'proposed_repair_cost': float(analysis['proposed_repair_cost']),
            'projected_total_repair_cost': float(analysis['projected_total_repair_cost']),
            'repair_to_value_ratio': float(analysis['repair_to_value_ratio']),
            'ber_triggered': analysis['ber_triggered'],
            'recommendation': analysis['recommendation'],
            'estimated_trade_in_credit': float(analysis['total_credit']),
        }

    @staticmethod
    def transfer_ownership(appliance_id: int, current_user: User, target_customer_email: str, notes: str | None = None) -> dict:
        row = _get_appliance_for_actor(appliance_id, current_user)
        if row.status != 'ACTIVE':
            raise PassportStateError(f"Only ACTIVE appliances can be transferred (current: {row.status}).")

        email = str(target_customer_email or '').strip().lower()
        target_user = User.query.filter_by(email=email, role='CUSTOMER').first()
        if not target_user or not target_user.customer_profile:
            raise PassportNotFoundError(f"Target customer account '{email}' not found.")

        new_cust_id = target_user.customer_profile.id
        if new_cust_id == row.customer_id:
            raise PassportValidationError("Cannot transfer ownership to the same customer.")

        old_cust_id = row.customer_id
        row.customer_id = new_cust_id
        transfer = ApplianceOwnershipTransfer(
            transfer_code=f"XFER-{uuid.uuid4().hex[:8].upper()}",
            appliance_id=row.id,
            from_customer_id=old_cust_id,
            to_customer_id=new_cust_id,
            resale_verified=True,
            notes=str(notes or 'Verified customer ownership handover')[:500],
        )
        db.session.add(transfer)
        db.session.add(
            ApplianceServiceEvent(
                appliance_id=row.id,
                event_type='OWNERSHIP_TRANSFER',
                event_date=datetime.now(timezone.utc).date(),
                repair_cost=Decimal('0.00'),
                health_score_after=row.health_score,
                technician_notes=f"Transferred from customer #{old_cust_id} to #{new_cust_id}.",
                actor_user_id=current_user.id,
            )
        )
        db.session.commit()
        return {
            'appliance': row.to_dict(),
            'transfer': transfer.to_dict(),
        }

    @staticmethod
    def create_trade_in_quote(appliance_id: int, current_user: User, proposed_repair_cost='0.00') -> dict:
        row = _get_appliance_for_actor(appliance_id, current_user)
        if row.status != 'ACTIVE':
            raise PassportStateError(f"Appliance in status '{row.status}' is not eligible for trade-in.")
        proposed = validate_decimal_money(proposed_repair_cost, 'proposed_repair_cost')
        eval_res = evaluate_ber_and_trade_in(row, proposed_repair_cost=proposed)
        quote = EWasteTradeInQuote(
            quote_code=f"EWQ-{uuid.uuid4().hex[:8].upper()}",
            appliance_id=row.id,
            customer_id=row.customer_id,
            age_years=eval_res['age_years'],
            repair_to_value_ratio=eval_res['repair_to_value_ratio'],
            ber_triggered=eval_res['ber_triggered'],
            trade_in_value=eval_res['trade_in_value'],
            ewaste_recycling_bonus=eval_res['ewaste_recycling_bonus'],
            total_credit=eval_res['total_credit'],
            certificate_hash=eval_res['certificate_hash'],
            status='QUOTED',
        )
        db.session.add(quote)
        db.session.commit()
        return quote.to_dict()

    @staticmethod
    def accept_trade_in_quote(quote_id: int, current_user: User, mode: str = 'TRADED_IN') -> dict:
        quote = db.session.get(EWasteTradeInQuote, quote_id)
        if not quote:
            raise PassportNotFoundError(f"Trade-in quote {quote_id} not found.")
        row = _get_appliance_for_actor(quote.appliance_id, current_user)
        if quote.status != 'QUOTED':
            raise PassportStateError(f"Quote {quote.quote_code} is already '{quote.status}'.")

        norm_mode = str(mode or 'TRADED_IN').strip().upper()
        if norm_mode not in ('TRADED_IN', 'RECYCLED_EWASTE'):
            raise PassportValidationError("mode must be TRADED_IN or RECYCLED_EWASTE.")

        quote.status = 'ACCEPTED'
        row.status = norm_mode
        db.session.add(
            ApplianceServiceEvent(
                appliance_id=row.id,
                event_type='EWASTE_RECYCLE' if norm_mode == 'RECYCLED_EWASTE' else 'TRADE_IN_VALUATION',
                event_date=datetime.now(timezone.utc).date(),
                repair_cost=Decimal('0.00'),
                health_score_after=row.health_score,
                technician_notes=f"Quote {quote.quote_code} accepted ({norm_mode}), cert {quote.certificate_hash[:12]}.",
                actor_user_id=current_user.id,
            )
        )
        db.session.commit()
        return {
            'quote': quote.to_dict(),
            'appliance': row.to_dict(),
        }

    @staticmethod
    def analytics_overview() -> dict:
        apps = CustomerAppliance.query.all()
        quotes = EWasteTradeInQuote.query.all()
        avg_health = round(sum(a.health_score for a in apps) / len(apps), 1) if apps else 100.0
        return {
            'total_passports': len(apps),
            'active_passports': sum(1 for a in apps if a.status == 'ACTIVE'),
            'traded_or_recycled_count': sum(1 for a in apps if a.status in ('TRADED_IN', 'RECYCLED_EWASTE')),
            'average_health_score': avg_health,
            'ber_triggered_quotes': sum(1 for q in quotes if q.ber_triggered),
        }
