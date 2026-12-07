"""
FIXCONNECT - Customer Feedback, NPS Surveys & Review Moderation Service
Orchestrates CSAT survey templates, post-repair survey submission, automated detractor
recovery creation (NPS <= threshold), review moderation workflows, technician CSAT digests,
cohort trend analytics, and JSON/CSV exports.
"""

from collections import Counter
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
import uuid

from backend.extensions import db
from backend.models import Booking, Customer, Technician, User
from backend.domains.customer_feedback.models import (
    CsatSurveyTemplate,
    DEFAULT_DIMENSION_WEIGHTS,
    DetractorRecoveryAction,
    MODERATION_REASON_CODES,
    MODERATION_STATUSES,
    NPS_CATEGORIES,
    PostRepairSurveyResponse,
    RECOVERY_PRIORITIES,
    RECOVERY_STATUSES,
    ReviewModerationTicket,
)
from backend.domains.customer_feedback.scoring_engine import (
    classify_nps,
    compare_rolling_cohort_trends,
    compute_csat_confidence_interval,
    compute_nps_breakdown,
    compute_weighted_csat,
    export_detractors_csv,
    export_responses_csv,
    extract_sentiment_and_tags,
    scan_moderation_policy,
)
from backend.domains.customer_feedback.validators import (
    FeedbackConflictError,
    FeedbackForbiddenError,
    FeedbackNotFoundError,
    FeedbackValidationError,
    validate_enum,
    validate_moderation_decision,
    validate_month_opt,
    validate_recovery_update,
    validate_survey_submission,
    validate_template_payload,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _normalize_appliance_segment(device_category: str | None) -> str:
    raw = (device_category or '').strip().upper().replace(' ', '_')
    mapping = {
        'AIR_CONDITIONER': 'AC',
        'AC': 'AC',
        'REFRIGERATOR': 'REFRIGERATOR',
        'WASHING_MACHINE': 'WASHING_MACHINE',
        'TELEVISION': 'TV',
        'TV': 'TV',
        'MICROWAVE_OVEN': 'MICROWAVE',
        'MICROWAVE': 'MICROWAVE',
        'WATER_PURIFIER': 'RO_PURIFIER',
        'RO_PURIFIER': 'RO_PURIFIER',
        'LAPTOP': 'LAPTOP',
        'LAPTOP_&_COMPUTER': 'LAPTOP',
    }
    return mapping.get(raw, 'ALL')


def _detractor_priority_and_sla(nps_score: int, now: datetime) -> tuple[str, datetime]:
    if nps_score <= 2:
        return 'CRITICAL', now + timedelta(hours=4)
    if nps_score <= 4:
        return 'HIGH', now + timedelta(hours=12)
    return 'MEDIUM', now + timedelta(hours=24)


class CustomerFeedbackService:
    """Business logic orchestrator for Domain 26: Customer Feedback, NPS & Review Moderation."""

    # ------------------------------------------------------------------
    # CSAT Survey Templates CRUD
    # ------------------------------------------------------------------
    @staticmethod
    def list_templates(active_only: bool = False) -> list[dict]:
        query = CsatSurveyTemplate.query
        if active_only:
            query = query.filter_by(is_active=True)
        rows = query.order_by(CsatSurveyTemplate.id.desc()).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def get_template(template_id: int) -> dict:
        tpl = db.session.get(CsatSurveyTemplate, template_id)
        if not tpl:
            raise FeedbackNotFoundError(f"Survey template {template_id} not found.")
        return tpl.to_dict()

    @staticmethod
    def create_template(payload: dict, actor_user_id: int | None = None) -> dict:
        data = validate_template_payload(payload, partial=False)
        code = data['template_code'] or f"CSAT-{data['appliance_segment'][:6]}-{uuid.uuid4().hex[:6].upper()}"

        if CsatSurveyTemplate.query.filter_by(template_code=code).first():
            raise FeedbackConflictError(f"template_code '{code}' already exists.")

        tpl = CsatSurveyTemplate(
            template_code=code,
            title=data['title'],
            appliance_segment=data['appliance_segment'],
            nps_question=data['nps_question'],
            dimension_weights_json=json.dumps(data['dimension_weights']),
            follow_up_prompts_json=json.dumps(data['follow_up_prompts']),
            auto_detractor_threshold=data['auto_detractor_threshold'],
            is_active=data['is_active'],
            version=1,
            created_by_user_id=actor_user_id,
        )
        db.session.add(tpl)
        db.session.commit()
        return tpl.to_dict()

    @staticmethod
    def update_template(template_id: int, payload: dict) -> dict:
        tpl = db.session.get(CsatSurveyTemplate, template_id)
        if not tpl:
            raise FeedbackNotFoundError(f"Survey template {template_id} not found.")

        data = validate_template_payload(payload, partial=True)
        if not data:
            raise FeedbackValidationError("No updatable fields provided.")

        if 'template_code' in data and data['template_code'] and data['template_code'] != tpl.template_code:
            existing = CsatSurveyTemplate.query.filter_by(template_code=data['template_code']).first()
            if existing and existing.id != tpl.id:
                raise FeedbackConflictError(f"template_code '{data['template_code']}' already exists.")
            tpl.template_code = data['template_code']

        if 'title' in data:
            tpl.title = data['title']
        if 'appliance_segment' in data:
            tpl.appliance_segment = data['appliance_segment']
        if 'nps_question' in data:
            tpl.nps_question = data['nps_question']
        if 'dimension_weights' in data:
            tpl.dimension_weights_json = json.dumps(data['dimension_weights'])
        if 'follow_up_prompts' in data:
            tpl.follow_up_prompts_json = json.dumps(data['follow_up_prompts'])
        if 'auto_detractor_threshold' in data:
            tpl.auto_detractor_threshold = data['auto_detractor_threshold']
        if 'is_active' in data:
            tpl.is_active = data['is_active']

        tpl.version = int(tpl.version or 1) + 1
        tpl.updated_at = _utcnow()
        db.session.commit()
        return tpl.to_dict()

    @staticmethod
    def delete_template(template_id: int) -> dict:
        tpl = db.session.get(CsatSurveyTemplate, template_id)
        if not tpl:
            raise FeedbackNotFoundError(f"Survey template {template_id} not found.")
        code = tpl.template_code
        db.session.delete(tpl)
        db.session.commit()
        return {'deleted_id': template_id, 'template_code': code}

    # ------------------------------------------------------------------
    # Post-Repair Survey Submission & Customer/Technician Views
    # ------------------------------------------------------------------
    @staticmethod
    def _resolve_template_for_booking(template_id: int | None, device_category: str | None) -> tuple[CsatSurveyTemplate | None, dict, int]:
        if template_id is not None:
            tpl = db.session.get(CsatSurveyTemplate, template_id)
            if not tpl:
                raise FeedbackNotFoundError(f"Survey template {template_id} not found.")
            if not tpl.is_active:
                raise FeedbackValidationError(f"Survey template {template_id} is inactive.")
            weights = json.loads(tpl.dimension_weights_json)
            return tpl, weights, int(tpl.auto_detractor_threshold)

        segment = _normalize_appliance_segment(device_category)
        tpl = (
            CsatSurveyTemplate.query.filter_by(appliance_segment=segment, is_active=True)
            .order_by(CsatSurveyTemplate.id.desc())
            .first()
        )
        if not tpl and segment != 'ALL':
            tpl = (
                CsatSurveyTemplate.query.filter_by(appliance_segment='ALL', is_active=True)
                .order_by(CsatSurveyTemplate.id.desc())
                .first()
            )
        if tpl:
            return tpl, json.loads(tpl.dimension_weights_json), int(tpl.auto_detractor_threshold)
        return None, dict(DEFAULT_DIMENSION_WEIGHTS), 6

    @staticmethod
    def submit_survey(user: User, payload: dict) -> dict:
        customer = Customer.query.filter_by(user_id=user.id).first()
        if not customer:
            raise FeedbackForbiddenError("Only customers with an active customer profile can submit surveys.")

        data = validate_survey_submission(payload)
        booking = db.session.get(Booking, data['booking_id'])
        if not booking:
            raise FeedbackNotFoundError(f"Booking '{data['booking_id']}' not found.")

        if booking.customer_id != customer.id:
            raise FeedbackForbiddenError("You can only submit feedback for your own bookings.")

        if booking.status not in ('COMPLETED', 'REPAIR_DEFERRED'):
            raise FeedbackValidationError(
                f"Feedback can only be submitted for COMPLETED or REPAIR_DEFERRED bookings (current: {booking.status})."
            )

        if PostRepairSurveyResponse.query.filter_by(booking_id=booking.id).first():
            raise FeedbackConflictError(f"A survey has already been submitted for booking '{booking.id}'.")

        tpl, weights, detractor_threshold = CustomerFeedbackService._resolve_template_for_booking(
            data['template_id'],
            booking.device_category,
        )

        dims = {
            'punctuality': data['punctuality_rating'],
            'cleanliness': data['cleanliness_rating'],
            'transparency': data['transparency_rating'],
            'explanation_clarity': data['explanation_clarity_rating'],
        }
        csat_res = compute_weighted_csat(
            punctuality=dims['punctuality'],
            cleanliness=dims['cleanliness'],
            transparency=dims['transparency'],
            explanation_clarity=dims['explanation_clarity'],
            weights=weights,
        )
        nps_cat = classify_nps(data['nps_score'])
        sentiment_res = extract_sentiment_and_tags(
            comment=data['review_comment'],
            nps_score=data['nps_score'],
            dimensions=dims,
        )
        mod_scan = scan_moderation_policy(
            comment=data['review_comment'],
            title=data['review_title'],
        )

        now = _utcnow()
        has_text = bool(data['review_comment'] or data['review_title'])
        if not has_text:
            initial_mod_status = 'APPROVED'
            is_published = True
            decided_at = now
        elif mod_scan['auto_flagged']:
            initial_mod_status = 'FLAGGED'
            is_published = False
            decided_at = None
        else:
            initial_mod_status = 'PENDING_REVIEW'
            is_published = False
            decided_at = None

        response_ref = f"CF-{now.strftime('%Y%m')}-{uuid.uuid4().hex[:8].upper()}"
        survey = PostRepairSurveyResponse(
            response_ref=response_ref,
            template_id=tpl.id if tpl else None,
            booking_id=booking.id,
            customer_id=customer.id,
            technician_id=booking.technician_id,
            customer_user_id=user.id,
            channel=data['channel'],
            nps_score=data['nps_score'],
            nps_category=nps_cat,
            punctuality_rating=dims['punctuality'],
            cleanliness_rating=dims['cleanliness'],
            transparency_rating=dims['transparency'],
            explanation_clarity_rating=dims['explanation_clarity'],
            weighted_csat_score=csat_res['weighted_csat_score'],
            review_title=data['review_title'],
            review_comment=data['review_comment'],
            sentiment_label=sentiment_res['sentiment_label'],
            sentiment_score=sentiment_res['sentiment_score'],
            extracted_tags_json=json.dumps(sentiment_res['extracted_tags']),
            is_public_published=is_published,
            cohort_month=now.strftime('%Y-%m'),
            appliance_category=_normalize_appliance_segment(booking.device_category),
            submitted_at=now,
        )
        db.session.add(survey)
        db.session.flush()

        mod_ticket = ReviewModerationTicket(
            ticket_ref=f"MOD-{uuid.uuid4().hex[:8].upper()}",
            survey_response_id=survey.id,
            status=initial_mod_status,
            auto_flagged=mod_scan['auto_flagged'],
            reason_code=mod_scan['reason_code'],
            flagged_terms_json=json.dumps(mod_scan['flagged_terms']),
            toxicity_score=mod_scan['toxicity_score'],
            redacted_comment=mod_scan['redacted_comment'],
            decided_at=decided_at,
        )
        db.session.add(mod_ticket)

        recovery_obj = None
        if data['nps_score'] <= detractor_threshold:
            priority, sla_due = _detractor_priority_and_sla(data['nps_score'], now)
            recovery_obj = DetractorRecoveryAction(
                recovery_ref=f"REC-{uuid.uuid4().hex[:8].upper()}",
                survey_response_id=survey.id,
                booking_id=booking.id,
                customer_id=customer.id,
                technician_id=booking.technician_id,
                nps_score=data['nps_score'],
                priority=priority,
                status='OPEN',
                sla_due_at=sla_due,
            )
            db.session.add(recovery_obj)

        db.session.commit()

        return {
            'survey': survey.to_dict(),
            'moderation_ticket': mod_ticket.to_dict(),
            'detractor_recovery': recovery_obj.to_dict(reference_now=now) if recovery_obj else None,
            'scoring_summary': {
                'weighted_csat_score': csat_res['weighted_csat_score'],
                'csat_pct': csat_res['csat_pct'],
                'weakest_dimension': csat_res['weakest_dimension'],
                'sentiment_label': sentiment_res['sentiment_label'],
                'extracted_tags': sentiment_res['extracted_tags'],
            },
        }

    @staticmethod
    def list_my_surveys(user: User) -> list[dict]:
        role = (user.role or '').upper()
        if role == 'CUSTOMER':
            cust = Customer.query.filter_by(user_id=user.id).first()
            if not cust:
                return []
            rows = (
                PostRepairSurveyResponse.query.filter_by(customer_id=cust.id)
                .order_by(PostRepairSurveyResponse.submitted_at.desc())
                .all()
            )
            return [r.to_dict(include_comment=True) for r in rows]

        if role == 'TECHNICIAN':
            tech = Technician.query.filter_by(user_id=user.id).first()
            if not tech:
                return []
            rows = (
                PostRepairSurveyResponse.query.filter_by(technician_id=tech.id)
                .order_by(PostRepairSurveyResponse.submitted_at.desc())
                .all()
            )
            output = []
            for r in rows:
                mod_status = r.moderation_ticket.status if r.moderation_ticket else 'PENDING_REVIEW'
                output.append(r.to_dict(include_comment=(mod_status != 'HIDDEN')))
            return output

        rows = PostRepairSurveyResponse.query.order_by(PostRepairSurveyResponse.submitted_at.desc()).all()
        return [r.to_dict(include_comment=True) for r in rows]

    @staticmethod
    def get_survey_detail(survey_id: int, user: User) -> dict:
        survey = db.session.get(PostRepairSurveyResponse, survey_id)
        if not survey:
            raise FeedbackNotFoundError(f"Survey response {survey_id} not found.")

        role = (user.role or '').upper()
        if role == 'CUSTOMER':
            cust = Customer.query.filter_by(user_id=user.id).first()
            if not cust or survey.customer_id != cust.id:
                raise FeedbackForbiddenError("You do not have permission to view this survey.")
            include_comment = True
        elif role == 'TECHNICIAN':
            tech = Technician.query.filter_by(user_id=user.id).first()
            if not tech or survey.technician_id != tech.id:
                raise FeedbackForbiddenError("You do not have permission to view this survey.")
            mod_status = survey.moderation_ticket.status if survey.moderation_ticket else 'PENDING_REVIEW'
            include_comment = mod_status != 'HIDDEN'
        elif role == 'ADMIN':
            include_comment = True
        else:
            raise FeedbackForbiddenError("Unauthorized role.")

        return {
            'survey': survey.to_dict(include_comment=include_comment),
            'moderation_ticket': survey.moderation_ticket.to_dict() if survey.moderation_ticket else None,
            'detractor_recovery': survey.detractor_recovery.to_dict() if (role == 'ADMIN' and survey.detractor_recovery) else None,
        }

    @staticmethod
    def list_all_surveys(
        cohort_month: str | None = None,
        nps_category: str | None = None,
        technician_id: int | None = None,
        appliance_category: str | None = None,
    ) -> list[dict]:
        query = PostRepairSurveyResponse.query
        month_clean = validate_month_opt(cohort_month, 'cohort_month')
        if month_clean:
            query = query.filter_by(cohort_month=month_clean)
        if nps_category:
            query = query.filter_by(nps_category=validate_enum(nps_category, NPS_CATEGORIES, 'nps_category'))
        if technician_id is not None:
            query = query.filter_by(technician_id=int(technician_id))
        if appliance_category:
            query = query.filter_by(appliance_category=str(appliance_category).strip().upper())

        rows = query.order_by(PostRepairSurveyResponse.submitted_at.desc()).all()
        return [r.to_dict(include_comment=True) for r in rows]

    # ------------------------------------------------------------------
    # Review Moderation Queue & Decision Workflows
    # ------------------------------------------------------------------
    @staticmethod
    def list_moderation_queue(
        status: str | None = None,
        reason_code: str | None = None,
        auto_flagged: bool | None = None,
    ) -> dict:
        query = ReviewModerationTicket.query
        if status:
            query = query.filter_by(status=validate_enum(status, MODERATION_STATUSES, 'status'))
        if reason_code:
            query = query.filter_by(reason_code=validate_enum(reason_code, MODERATION_REASON_CODES, 'reason_code'))
        if auto_flagged is not None:
            query = query.filter_by(auto_flagged=bool(auto_flagged))

        tickets = query.order_by(ReviewModerationTicket.created_at.desc()).all()
        counts = Counter(t.status for t in ReviewModerationTicket.query.all())
        return {
            'tickets': [t.to_dict() for t in tickets],
            'count': len(tickets),
            'status_counts': {s: counts.get(s, 0) for s in MODERATION_STATUSES},
        }

    @staticmethod
    def decide_moderation(ticket_id: int, payload: dict, admin_user_id: int) -> dict:
        ticket = db.session.get(ReviewModerationTicket, ticket_id)
        if not ticket:
            raise FeedbackNotFoundError(f"Moderation ticket {ticket_id} not found.")

        data = validate_moderation_decision(ticket.status, payload)
        now = _utcnow()

        ticket.status = data['status']
        ticket.reason_code = data['reason_code']
        ticket.moderator_user_id = admin_user_id
        ticket.moderator_notes = data['moderator_notes']
        ticket.decided_at = now
        ticket.updated_at = now

        resp = ticket.survey_response
        if data['apply_redaction'] and resp and resp.review_comment:
            scan = scan_moderation_policy(resp.review_comment, resp.review_title)
            ticket.redacted_comment = scan['redacted_comment'] or resp.review_comment

        if resp:
            resp.is_public_published = (data['status'] == 'APPROVED')

        db.session.commit()
        return {
            'ticket': ticket.to_dict(),
            'is_public_published': bool(resp.is_public_published) if resp else False,
        }

    # ------------------------------------------------------------------
    # Detractor Recovery Inbox & Resolution
    # ------------------------------------------------------------------
    @staticmethod
    def list_detractor_recoveries(
        status: str | None = None,
        priority: str | None = None,
        technician_id: int | None = None,
    ) -> dict:
        query = DetractorRecoveryAction.query
        if status:
            query = query.filter_by(status=validate_enum(status, RECOVERY_STATUSES, 'status'))
        if priority:
            query = query.filter_by(priority=validate_enum(priority, RECOVERY_PRIORITIES, 'priority'))
        if technician_id is not None:
            query = query.filter_by(technician_id=int(technician_id))

        now = _utcnow()
        rows = query.order_by(DetractorRecoveryAction.sla_due_at.asc()).all()
        items = [r.to_dict(reference_now=now) for r in rows]

        all_rows = DetractorRecoveryAction.query.all()
        status_counts = Counter(r.status for r in all_rows)
        breached_count = sum(
            1
            for r in all_rows
            if r.status not in ('RESOLVED', 'CLOSED_UNREACHABLE') and r.sla_due_at and now > r.sla_due_at
        )

        return {
            'recoveries': items,
            'count': len(items),
            'summary': {
                'total': len(all_rows),
                'open': status_counts.get('OPEN', 0),
                'in_progress': status_counts.get('OUTREACH_IN_PROGRESS', 0),
                'compensated': status_counts.get('COMPENSATED', 0),
                'resolved': status_counts.get('RESOLVED', 0),
                'sla_breached': breached_count,
            },
        }

    @staticmethod
    def get_detractor_recovery(recovery_id: int) -> dict:
        rec = db.session.get(DetractorRecoveryAction, recovery_id)
        if not rec:
            raise FeedbackNotFoundError(f"Detractor recovery action {recovery_id} not found.")
        return rec.to_dict()

    @staticmethod
    def update_detractor_recovery(recovery_id: int, payload: dict, admin_user_id: int) -> dict:
        rec = db.session.get(DetractorRecoveryAction, recovery_id)
        if not rec:
            raise FeedbackNotFoundError(f"Detractor recovery action {recovery_id} not found.")

        data = validate_recovery_update(rec.status, payload)
        now = _utcnow()

        rec.status = data['status']
        rec.assigned_admin_user_id = admin_user_id
        if data['outreach_channel']:
            rec.outreach_channel = data['outreach_channel']
        if data['root_cause_category']:
            rec.root_cause_category = data['root_cause_category']
        if data['resolution_notes'] is not None:
            rec.resolution_notes = data['resolution_notes']
        if data['compensation_inr'] > Decimal('0.00'):
            rec.compensation_inr = data['compensation_inr']
        if data['follow_up_nps_score'] is not None:
            rec.follow_up_nps_score = data['follow_up_nps_score']

        if rec.first_contacted_at is None and data['status'] in (
            'OUTREACH_IN_PROGRESS',
            'COMPENSATED',
            'RESOLVED',
            'CLOSED_UNREACHABLE',
        ):
            rec.first_contacted_at = now

        if data['status'] in ('RESOLVED', 'CLOSED_UNREACHABLE'):
            rec.resolved_at = now

        rec.updated_at = now
        db.session.commit()
        return rec.to_dict(reference_now=now)

    # ------------------------------------------------------------------
    # Technician CSAT Digest & Leaderboard
    # ------------------------------------------------------------------
    @staticmethod
    def get_technician_csat_digest(
        technician_id: int | None = None,
        cohort_month: str | None = None,
    ) -> dict:
        month_clean = validate_month_opt(cohort_month, 'cohort_month')
        query = PostRepairSurveyResponse.query
        if technician_id is not None:
            query = query.filter_by(technician_id=int(technician_id))
        if month_clean:
            query = query.filter_by(cohort_month=month_clean)

        rows = query.all()
        grouped: dict[int, list[PostRepairSurveyResponse]] = {}
        for r in rows:
            grouped.setdefault(r.technician_id, []).append(r)

        tech_map = {t.id: t for t in Technician.query.all()}
        leaderboard = []
        for tid, items in grouped.items():
            tech = tech_map.get(tid)
            n = len(items)
            nps_info = compute_nps_breakdown(i.nps_score for i in items)
            csat_ci = compute_csat_confidence_interval(i.weighted_csat_score for i in items)
            tag_counts = Counter()
            for i in items:
                for t in json.loads(i.extracted_tags_json or '[]'):
                    tag_counts[t] += 1

            leaderboard.append({
                'technician_id': tid,
                'technician_name': tech.name if tech else f"Technician #{tid}",
                'specialty': tech.specialty if tech else None,
                'response_count': n,
                'nps_score': nps_info['nps_score'],
                'detractor_count': nps_info['detractors'],
                'promoter_count': nps_info['promoters'],
                'weighted_csat_avg': csat_ci['mean'],
                'csat_ci_95': {'lower': csat_ci['lower'], 'upper': csat_ci['upper']},
                'dimension_averages': {
                    'punctuality': round(sum(i.punctuality_rating for i in items) / n, 2),
                    'cleanliness': round(sum(i.cleanliness_rating for i in items) / n, 2),
                    'transparency': round(sum(i.transparency_rating for i in items) / n, 2),
                    'explanation_clarity': round(sum(i.explanation_clarity_rating for i in items) / n, 2),
                },
                'top_tags': [tag for tag, _ in tag_counts.most_common(4)],
            })

        leaderboard.sort(key=lambda x: (x['weighted_csat_avg'], x['nps_score'], x['response_count']), reverse=True)
        return {
            'cohort_month': month_clean,
            'technician_count': len(leaderboard),
            'leaderboard': leaderboard,
        }

    @staticmethod
    def get_my_technician_digest(user: User, cohort_month: str | None = None) -> dict:
        tech = Technician.query.filter_by(user_id=user.id).first()
        if not tech:
            raise FeedbackNotFoundError("Technician profile not found for current user.")
        digest = CustomerFeedbackService.get_technician_csat_digest(
            technician_id=tech.id,
            cohort_month=cohort_month,
        )
        entry = digest['leaderboard'][0] if digest['leaderboard'] else {
            'technician_id': tech.id,
            'technician_name': tech.name,
            'specialty': tech.specialty,
            'response_count': 0,
            'nps_score': 0.0,
            'detractor_count': 0,
            'promoter_count': 0,
            'weighted_csat_avg': 0.0,
            'csat_ci_95': {'lower': 0.0, 'upper': 0.0},
            'dimension_averages': {
                'punctuality': 0.0,
                'cleanliness': 0.0,
                'transparency': 0.0,
                'explanation_clarity': 0.0,
            },
            'top_tags': [],
        }
        return {'digest': entry, 'cohort_month': digest['cohort_month']}

    # ------------------------------------------------------------------
    # Analytics Overview & JSON / CSV Export
    # ------------------------------------------------------------------
    @staticmethod
    def get_analytics_overview(
        cohort_month: str | None = None,
        appliance_category: str | None = None,
    ) -> dict:
        month_clean = validate_month_opt(cohort_month, 'cohort_month')
        query = PostRepairSurveyResponse.query
        if month_clean:
            query = query.filter_by(cohort_month=month_clean)
        if appliance_category:
            query = query.filter_by(appliance_category=str(appliance_category).strip().upper())

        rows = query.all()
        nps_summary = compute_nps_breakdown(r.nps_score for r in rows)
        csat_ci = compute_csat_confidence_interval(r.weighted_csat_score for r in rows)

        n = len(rows)
        dim_avgs = {
            'punctuality': round(sum(r.punctuality_rating for r in rows) / n, 2) if n else 0.0,
            'cleanliness': round(sum(r.cleanliness_rating for r in rows) / n, 2) if n else 0.0,
            'transparency': round(sum(r.transparency_rating for r in rows) / n, 2) if n else 0.0,
            'explanation_clarity': round(sum(r.explanation_clarity_rating for r in rows) / n, 2) if n else 0.0,
        }

        all_rows = PostRepairSurveyResponse.query.all()
        cohort_trends = compare_rolling_cohort_trends(all_rows, target_cohort_month=month_clean)

        tag_counts = Counter()
        sentiment_counts = Counter()
        for r in rows:
            sentiment_counts[r.sentiment_label] += 1
            for t in json.loads(r.extracted_tags_json or '[]'):
                tag_counts[t] += 1

        mod_queue = CustomerFeedbackService.list_moderation_queue()
        detractors = CustomerFeedbackService.list_detractor_recoveries()

        all_rec_rows = DetractorRecoveryAction.query.all()
        total_comp = sum(Decimal(str(rec.compensation_inr or 0)) for rec in all_rec_rows)
        resolved_count = sum(1 for rec in all_rec_rows if rec.status == 'RESOLVED')
        recovery_rate_pct = round((resolved_count / len(all_rec_rows)) * 100.0, 2) if all_rec_rows else 0.0

        return {
            'filters': {
                'cohort_month': month_clean,
                'appliance_category': appliance_category,
            },
            'nps': nps_summary,
            'csat': {
                **csat_ci,
                'dimension_averages': dim_avgs,
            },
            'sentiment_distribution': dict(sentiment_counts),
            'top_tags': [{'tag': tag, 'count': cnt} for tag, cnt in tag_counts.most_common(8)],
            'cohort_trends': cohort_trends,
            'moderation_summary': mod_queue['status_counts'],
            'detractor_summary': {
                **detractors['summary'],
                'recovery_rate_pct': recovery_rate_pct,
                'total_compensation_inr': float(total_comp),
            },
        }

    @staticmethod
    def export_analytics(
        dataset: str = 'responses',
        fmt: str = 'csv',
        cohort_month: str | None = None,
    ) -> dict:
        kind = (dataset or 'responses').strip().lower()
        out_fmt = (fmt or 'csv').strip().lower()

        if kind == 'responses':
            rows = CustomerFeedbackService.list_all_surveys(cohort_month=cohort_month)
            if out_fmt == 'json':
                return {'format': 'json', 'dataset': 'responses', 'data': rows}
            return {
                'format': 'csv',
                'dataset': 'responses',
                'filename': 'customer_feedback_responses.csv',
                'content': export_responses_csv(rows),
            }

        if kind == 'detractors':
            rows = CustomerFeedbackService.list_detractor_recoveries()['recoveries']
            if out_fmt == 'json':
                return {'format': 'json', 'dataset': 'detractors', 'data': rows}
            return {
                'format': 'csv',
                'dataset': 'detractors',
                'filename': 'customer_feedback_detractors.csv',
                'content': export_detractors_csv(rows),
            }

        raise FeedbackValidationError("dataset must be 'responses' or 'detractors'.")
