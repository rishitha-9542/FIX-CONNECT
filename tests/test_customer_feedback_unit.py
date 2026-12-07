"""
Unit tests for Domain 26: Customer Feedback scoring_engine and validators.
"""

from decimal import Decimal
import pytest

from backend.domains.customer_feedback.scoring_engine import (
    classify_nps,
    compare_rolling_cohort_trends,
    compute_csat_confidence_interval,
    compute_nps_breakdown,
    compute_weighted_csat,
    extract_sentiment_and_tags,
    scan_moderation_policy,
)
from backend.domains.customer_feedback.validators import (
    FeedbackValidationError,
    validate_moderation_decision,
    validate_recovery_update,
    validate_survey_submission,
    validate_template_payload,
)


def test_classify_nps_boundaries():
    assert classify_nps(0) == 'DETRACTOR'
    assert classify_nps(6) == 'DETRACTOR'
    assert classify_nps(7) == 'PASSIVE'
    assert classify_nps(8) == 'PASSIVE'
    assert classify_nps(9) == 'PROMOTER'
    assert classify_nps(10) == 'PROMOTER'

    with pytest.raises(ValueError):
        classify_nps(-1)
    with pytest.raises(ValueError):
        classify_nps(11)


def test_compute_nps_breakdown_and_ci():
    empty = compute_nps_breakdown([])
    assert empty['total_responses'] == 0
    assert empty['nps_score'] == 0.0
    assert empty['confidence_interval_95']['lower'] == 0.0

    # 6 promoters (60%), 2 passives (20%), 2 detractors (20%) => NPS = +40.0
    res = compute_nps_breakdown([10, 10, 9, 9, 9, 9, 8, 7, 5, 3])
    assert res['total_responses'] == 10
    assert res['promoters'] == 6
    assert res['passives'] == 2
    assert res['detractors'] == 2
    assert res['nps_score'] == 40.0
    ci = res['confidence_interval_95']
    assert ci['lower'] < 40.0 < ci['upper']
    assert ci['margin_of_error'] > 0.0


def test_compute_weighted_csat_and_ci():
    csat = compute_weighted_csat(
        punctuality=5,
        cleanliness=4,
        transparency=5,
        explanation_clarity=3,
    )
    # 5*0.25 + 4*0.20 + 5*0.30 + 3*0.25 = 1.25 + 0.80 + 1.50 + 0.75 = 4.30
    assert csat['weighted_csat_score'] == 4.3
    assert csat['csat_pct'] == 86.0
    assert csat['weakest_dimension'] == 'explanation_clarity'

    ci_empty = compute_csat_confidence_interval([])
    assert ci_empty['count'] == 0

    ci_one = compute_csat_confidence_interval([4.5])
    assert ci_one['mean'] == 4.5
    assert ci_one['lower'] == 4.5

    ci_many = compute_csat_confidence_interval([4.3, 4.8, 3.9, 4.6])
    assert ci_many['count'] == 4
    assert ci_many['lower'] < ci_many['mean'] < ci_many['upper']


def test_extract_sentiment_and_tags():
    pos = extract_sentiment_and_tags(
        "Technician was punctual, clean, and explained the transparent pricing clearly.",
        nps_score=10,
        dimensions={'punctuality': 5, 'cleanliness': 5, 'transparency': 5, 'explanation_clarity': 5},
    )
    assert pos['sentiment_label'] == 'POSITIVE'
    assert pos['sentiment_score'] > 0.25
    assert 'PUNCTUALITY_PRAISE' in pos['extracted_tags']
    assert 'PRICING_TRANSPARENCY' in pos['extracted_tags']

    crit = extract_sentiment_and_tags(
        "Worst service, technician was late, rude, overcharged with hidden fees and damaged parts.",
        nps_score=1,
        dimensions={'punctuality': 1, 'cleanliness': 2, 'transparency': 1, 'explanation_clarity': 1},
    )
    assert crit['sentiment_label'] == 'CRITICAL'
    assert crit['sentiment_score'] <= -0.65
    assert 'DELAY_ISSUE' in crit['extracted_tags']
    assert 'BILLING_CONCERN' in crit['extracted_tags']


def test_scan_moderation_policy_detects_profanity_pii_and_spam():
    clean = scan_moderation_policy("Great repair work and quick turnaround.")
    assert clean['auto_flagged'] is False
    assert clean['reason_code'] == 'NONE'

    profane = scan_moderation_policy("This technician is an idiot and wasted my time.")
    assert profane['auto_flagged'] is True
    assert profane['reason_code'] == 'PROFANITY'
    assert 'idiot' in profane['flagged_terms']
    assert '*****' in profane['redacted_comment']

    pii = scan_moderation_policy("Call me on 9848012345 or email test.user@example.com for bill.")
    assert pii['auto_flagged'] is True
    assert pii['reason_code'] == 'PII_LEAK'
    assert '[REDACTED_PHONE]' in pii['redacted_comment']
    assert '[REDACTED_EMAIL]' in pii['redacted_comment']

    spam = scan_moderation_policy("Visit https://spam.example.com for promo code discounts!")
    assert spam['auto_flagged'] is True
    assert spam['reason_code'] == 'SPAM_OR_PROMO'
    assert '[REMOVED_LINK]' in spam['redacted_comment']


def test_compare_rolling_cohort_trends():
    rows = [
        {'cohort_month': '2026-09', 'nps_score': 4, 'weighted_csat_score': 2.5},
        {'cohort_month': '2026-09', 'nps_score': 7, 'weighted_csat_score': 3.5},
        {'cohort_month': '2026-10', 'nps_score': 9, 'weighted_csat_score': 4.4},
        {'cohort_month': '2026-10', 'nps_score': 10, 'weighted_csat_score': 4.8},
    ]
    trend = compare_rolling_cohort_trends(rows)
    assert len(trend['cohorts']) == 2
    assert trend['cohorts'][0]['nps_score'] == -50.0
    assert trend['cohorts'][1]['nps_score'] == 100.0
    assert trend['cohorts'][1]['rolling_3m_nps'] == 25.0
    assert trend['comparison']['trend_direction'] == 'IMPROVING'
    assert trend['comparison']['delta_nps'] == 150.0


def test_validators_reject_invalid_payloads_and_transitions():
    with pytest.raises(FeedbackValidationError):
        validate_template_payload({
            'title': 'Bad Weights',
            'dimension_weights': {
                'punctuality': 0.5,
                'cleanliness': 0.5,
                'transparency': 0.5,
                'explanation_clarity': 0.5,
            },
        })

    with pytest.raises(FeedbackValidationError):
        validate_survey_submission({
            'booking_id': 'BK-1002',
            'nps_score': True,
            'punctuality_rating': 5,
            'cleanliness_rating': 5,
            'transparency_rating': 5,
            'explanation_clarity_rating': 5,
        })

    with pytest.raises(FeedbackValidationError):
        validate_moderation_decision('PENDING_REVIEW', {'status': 'HIDDEN', 'reason_code': 'NONE'})

    with pytest.raises(FeedbackValidationError):
        validate_recovery_update('OPEN', {
            'status': 'COMPENSATED',
            'compensation_inr': '0',
            'resolution_notes': 'Issued credit',
        })

    valid_rec = validate_recovery_update('OUTREACH_IN_PROGRESS', {
        'status': 'COMPENSATED',
        'outreach_channel': 'PHONE_CALL',
        'compensation_inr': '250.00',
        'follow_up_nps_score': 9,
        'resolution_notes': 'Issued INR 250 service credit voucher.',
    })
    assert valid_rec['compensation_inr'] == Decimal('250.00')
    assert valid_rec['follow_up_nps_score'] == 9
