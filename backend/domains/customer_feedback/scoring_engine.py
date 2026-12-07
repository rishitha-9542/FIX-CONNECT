"""
FIXCONNECT - Customer Feedback Scoring, Sentiment, Moderation Policy & Cohort Analytics Engine
Pure deterministic analytics engine:
- NPS classification & 95% Wald/multinomial confidence intervals
- Weighted 4-dimension technician CSAT (punctuality, cleanliness, transparency, explanation clarity)
- CSAT sample mean & 95% confidence intervals
- Lexicon-based sentiment scoring & aspect tag extraction
- Profanity / PII / spam moderation policy scanning & safe redaction
- Rolling cohort trend comparison (period-over-period & 3-month moving average)
"""

import csv
from decimal import Decimal, ROUND_HALF_UP
import io
import math
import re
from typing import Iterable

from backend.domains.customer_feedback.models import DEFAULT_DIMENSION_WEIGHTS

TWO = Decimal('0.01')
Z_95 = 1.96

POSITIVE_LEXICON = {
    'polite': 0.30,
    'punctual': 0.35,
    'on time': 0.35,
    'clean': 0.30,
    'neat': 0.25,
    'transparent': 0.35,
    'honest': 0.35,
    'explained': 0.30,
    'clear': 0.25,
    'professional': 0.35,
    'fast': 0.25,
    'quick': 0.25,
    'excellent': 0.45,
    'great': 0.35,
    'awesome': 0.40,
    'helpful': 0.30,
    'genuine': 0.35,
    'resolved': 0.25,
    'satisfied': 0.30,
}

NEGATIVE_LEXICON = {
    'late': -0.35,
    'delayed': -0.35,
    'rude': -0.45,
    'dirty': -0.40,
    'mess': -0.35,
    'overcharged': -0.50,
    'hidden': -0.40,
    'unclear': -0.30,
    'confused': -0.25,
    'broken': -0.40,
    'damage': -0.45,
    'damaged': -0.45,
    'unprofessional': -0.45,
    'worst': -0.55,
    'poor': -0.40,
    'bad': -0.35,
    'slow': -0.25,
    'scam': -0.60,
    'fraud': -0.65,
    'cheat': -0.60,
}

PROFANITY_WORDS = (
    'idiot',
    'stupid',
    'moron',
    'dumb',
    'trash',
    'bastard',
    'bloody',
    'crap',
    'hell',
    'loser',
)

SPAM_PATTERNS = (
    re.compile(r'https?://\S+', re.IGNORECASE),
    re.compile(r'\bwww\.\S+', re.IGNORECASE),
    re.compile(r'\b(promo\s*code|whatsapp\s*me|telegram|free\s*cash|click\s*here)\b', re.IGNORECASE),
)

PHONE_RE = re.compile(r'(?<!\d)(?:\+?\d[\d\s\-]{8,13}\d)(?!\d)')
EMAIL_RE = re.compile(r'[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}')
AADHAAR_RE = re.compile(r'\b\d{4}[\s\-]?\d{4}[\s\-]?\d{4}\b')


def _q(val: Decimal) -> Decimal:
    return val.quantize(TWO, rounding=ROUND_HALF_UP)


def _field(obj, name: str, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def classify_nps(nps_score: int) -> str:
    score = int(nps_score)
    if score < 0 or score > 10:
        raise ValueError("nps_score must be between 0 and 10")
    if score >= 9:
        return 'PROMOTER'
    if score >= 7:
        return 'PASSIVE'
    return 'DETRACTOR'


def compute_nps_breakdown(scores: Iterable[int]) -> dict:
    score_list = [int(s) for s in scores]
    total = len(score_list)
    if total == 0:
        return {
            'total_responses': 0,
            'promoters': 0,
            'passives': 0,
            'detractors': 0,
            'promoter_pct': 0.0,
            'passive_pct': 0.0,
            'detractor_pct': 0.0,
            'nps_score': 0.0,
            'confidence_interval_95': {
                'lower': 0.0,
                'upper': 0.0,
                'margin_of_error': 0.0,
                'std_error': 0.0,
            },
        }

    promoters = sum(1 for s in score_list if s >= 9)
    passives = sum(1 for s in score_list if 7 <= s <= 8)
    detractors = sum(1 for s in score_list if s <= 6)

    p = promoters / total
    pas = passives / total
    d = detractors / total

    nps = (p - d) * 100.0
    # Multinomial variance of X in {+1, 0, -1}: E[X^2] - (E[X])^2 = (p + d) - (p - d)^2
    variance = max(0.0, (p + d) - ((p - d) ** 2))
    std_err = math.sqrt(variance / total) * 100.0
    moe = Z_95 * std_err
    lower = max(-100.0, nps - moe)
    upper = min(100.0, nps + moe)

    return {
        'total_responses': total,
        'promoters': promoters,
        'passives': passives,
        'detractors': detractors,
        'promoter_pct': round(p * 100.0, 2),
        'passive_pct': round(pas * 100.0, 2),
        'detractor_pct': round(d * 100.0, 2),
        'nps_score': round(nps, 2),
        'confidence_interval_95': {
            'lower': round(lower, 2),
            'upper': round(upper, 2),
            'margin_of_error': round(moe, 2),
            'std_error': round(std_err, 2),
        },
    }


def compute_weighted_csat(
    punctuality: int,
    cleanliness: int,
    transparency: int,
    explanation_clarity: int,
    weights: dict[str, float] | None = None,
) -> dict:
    dims = {
        'punctuality': int(punctuality),
        'cleanliness': int(cleanliness),
        'transparency': int(transparency),
        'explanation_clarity': int(explanation_clarity),
    }
    for key, val in dims.items():
        if val < 1 or val > 5:
            raise ValueError(f"{key} rating must be between 1 and 5")

    w_src = dict(DEFAULT_DIMENSION_WEIGHTS if weights is None else weights)
    total_w = sum(Decimal(str(w_src[k])) for k in dims)
    if total_w <= Decimal('0'):
        raise ValueError("Dimension weights sum must be positive")

    norm_weights = {
        k: Decimal(str(w_src[k])) / total_w
        for k in dims
    }

    weighted_sum = Decimal('0.0000')
    breakdown = {}
    for k, rating in dims.items():
        contrib = Decimal(rating) * norm_weights[k]
        weighted_sum += contrib
        breakdown[k] = {
            'rating': rating,
            'weight': round(float(norm_weights[k]), 4),
            'weighted_contribution': float(_q(contrib)),
        }

    weighted_score = float(_q(weighted_sum))
    csat_pct = float(_q((Decimal(str(weighted_score)) / Decimal('5')) * Decimal('100')))

    weakest_dim = min(
        dims.keys(),
        key=lambda k: (dims[k], -float(norm_weights[k])),
    )

    return {
        'weighted_csat_score': weighted_score,
        'csat_pct': csat_pct,
        'weakest_dimension': weakest_dim,
        'dimension_breakdown': breakdown,
    }


def compute_csat_confidence_interval(scores: Iterable[float]) -> dict:
    vals = [float(v) for v in scores]
    n = len(vals)
    if n == 0:
        return {
            'count': 0,
            'mean': 0.0,
            'std_dev': 0.0,
            'std_error': 0.0,
            'lower': 0.0,
            'upper': 0.0,
        }
    mean_val = sum(vals) / n
    if n == 1:
        return {
            'count': 1,
            'mean': round(mean_val, 2),
            'std_dev': 0.0,
            'std_error': 0.0,
            'lower': round(mean_val, 2),
            'upper': round(mean_val, 2),
        }
    var = sum((x - mean_val) ** 2 for x in vals) / (n - 1)
    std_dev = math.sqrt(var)
    std_err = std_dev / math.sqrt(n)
    moe = Z_95 * std_err
    return {
        'count': n,
        'mean': round(mean_val, 2),
        'std_dev': round(std_dev, 3),
        'std_error': round(std_err, 3),
        'lower': round(max(1.0, mean_val - moe), 2),
        'upper': round(min(5.0, mean_val + moe), 2),
    }


def extract_sentiment_and_tags(
    comment: str | None,
    nps_score: int,
    dimensions: dict[str, int] | None = None,
) -> dict:
    text = (comment or '').lower()
    lex_score = 0.0
    hits = 0

    for phrase, weight in POSITIVE_LEXICON.items():
        if re.search(rf'\b{re.escape(phrase)}\b', text):
            lex_score += weight
            hits += 1

    for phrase, weight in NEGATIVE_LEXICON.items():
        if re.search(rf'\b{re.escape(phrase)}\b', text):
            lex_score += weight
            hits += 1

    # Normalize NPS (0..10) to [-1.0, +1.0]
    nps_signal = (int(nps_score) - 5) / 5.0
    if hits > 0:
        bounded_lex = max(-1.0, min(1.0, lex_score))
        combined = (0.55 * bounded_lex) + (0.45 * nps_signal)
    else:
        combined = nps_signal

    combined = round(max(-1.0, min(1.0, combined)), 3)

    if combined >= 0.25:
        label = 'POSITIVE'
    elif combined > -0.25:
        label = 'NEUTRAL'
    elif combined > -0.65:
        label = 'NEGATIVE'
    else:
        label = 'CRITICAL'

    tags: list[str] = []
    dims = dimensions or {}

    if dims.get('punctuality', 3) >= 4 or 'on time' in text or 'punctual' in text:
        tags.append('PUNCTUALITY_PRAISE')
    elif dims.get('punctuality', 3) <= 2 or 'late' in text or 'delayed' in text:
        tags.append('DELAY_ISSUE')

    if dims.get('cleanliness', 3) >= 4 or 'clean' in text or 'neat' in text:
        tags.append('CLEANLINESS_PRAISE')
    elif dims.get('cleanliness', 3) <= 2 or 'dirty' in text or 'mess' in text:
        tags.append('HYGIENE_CONCERN')

    if dims.get('transparency', 3) >= 4 or 'transparent' in text or 'honest' in text:
        tags.append('PRICING_TRANSPARENCY')
    elif dims.get('transparency', 3) <= 2 or 'overcharged' in text or 'hidden' in text:
        tags.append('BILLING_CONCERN')

    if dims.get('explanation_clarity', 3) >= 4 or 'explained' in text or 'clear' in text:
        tags.append('CLEAR_EXPLANATION')
    elif dims.get('explanation_clarity', 3) <= 2 or 'unclear' in text or 'confused' in text:
        tags.append('COMMUNICATION_GAP')

    if 'warranty' in text or 'repeat' in text or 'again' in text:
        tags.append('REPEAT_DEFECT_RISK')
    if 'professional' in text or 'genuine' in text:
        tags.append('TECHNICAL_EXPERTISE')

    # Deduplicate preserving order
    unique_tags = list(dict.fromkeys(tags))
    return {
        'sentiment_score': combined,
        'sentiment_label': label,
        'extracted_tags': unique_tags,
    }


def scan_moderation_policy(comment: str | None, title: str | None = None) -> dict:
    raw = f"{title or ''} {comment or ''}".strip()
    if not raw:
        return {
            'auto_flagged': False,
            'reason_code': 'NONE',
            'flagged_terms': [],
            'toxicity_score': 0.0,
            'recommended_status': 'APPROVED',
            'redacted_comment': None,
        }

    flagged_terms: list[str] = []
    reason_code = 'NONE'
    toxicity = 0.0
    redacted = comment or ''

    # 1. Profanity check
    for word in PROFANITY_WORDS:
        pattern = re.compile(rf'\b{re.escape(word)}\b', re.IGNORECASE)
        if pattern.search(raw):
            flagged_terms.append(word)
            toxicity += 0.35
            if redacted:
                redacted = pattern.sub('*' * len(word), redacted)

    if flagged_terms:
        reason_code = 'PROFANITY'

    # 2. PII leak check (emails, phones, Aadhaar-like numbers)
    pii_hits = []
    if EMAIL_RE.search(raw):
        pii_hits.append('EMAIL_ADDRESS')
        if redacted:
            redacted = EMAIL_RE.sub('[REDACTED_EMAIL]', redacted)
    if AADHAAR_RE.search(raw):
        pii_hits.append('ID_NUMBER')
        if redacted:
            redacted = AADHAAR_RE.sub('[REDACTED_ID]', redacted)
    if PHONE_RE.search(raw):
        pii_hits.append('PHONE_NUMBER')
        if redacted:
            redacted = PHONE_RE.sub('[REDACTED_PHONE]', redacted)

    if pii_hits:
        flagged_terms.extend(pii_hits)
        toxicity += 0.25
        if reason_code == 'NONE':
            reason_code = 'PII_LEAK'

    # 3. Spam / Promo URLs
    spam_hits = []
    for pat in SPAM_PATTERNS:
        m = pat.search(raw)
        if m:
            spam_hits.append(m.group(0)[:40])
            if redacted:
                redacted = pat.sub('[REMOVED_LINK]', redacted)

    if spam_hits:
        flagged_terms.extend(spam_hits)
        toxicity += 0.40
        if reason_code == 'NONE':
            reason_code = 'SPAM_OR_PROMO'

    toxicity = round(min(1.0, toxicity), 3)
    auto_flagged = len(flagged_terms) > 0
    recommended_status = 'FLAGGED' if auto_flagged else 'PENDING_REVIEW'

    return {
        'auto_flagged': auto_flagged,
        'reason_code': reason_code,
        'flagged_terms': list(dict.fromkeys(flagged_terms)),
        'toxicity_score': toxicity,
        'recommended_status': recommended_status,
        'redacted_comment': redacted if auto_flagged and comment else None,
    }


def compare_rolling_cohort_trends(
    responses: Iterable,
    target_cohort_month: str | None = None,
) -> dict:
    buckets: dict[str, list] = {}
    for row in responses:
        month = str(_field(row, 'cohort_month', '') or '').strip()
        if not month:
            continue
        buckets.setdefault(month, []).append(row)

    ordered_months = sorted(buckets.keys())
    series: list[dict] = []

    for idx, month in enumerate(ordered_months):
        rows = buckets[month]
        nps_info = compute_nps_breakdown(_field(r, 'nps_score', 0) for r in rows)
        csat_vals = [float(_field(r, 'weighted_csat_score', 0.0)) for r in rows]
        avg_csat = round(sum(csat_vals) / len(csat_vals), 2) if csat_vals else 0.0

        window_slice = series[max(0, idx - 2):idx] + [{'nps_score': nps_info['nps_score']}]
        rolling_3m_nps = round(sum(item['nps_score'] for item in window_slice) / len(window_slice), 2)

        series.append({
            'cohort_month': month,
            'response_count': nps_info['total_responses'],
            'nps_score': nps_info['nps_score'],
            'promoter_pct': nps_info['promoter_pct'],
            'detractor_pct': nps_info['detractor_pct'],
            'avg_weighted_csat': avg_csat,
            'rolling_3m_nps': rolling_3m_nps,
        })

    if not series:
        return {
            'cohorts': [],
            'comparison': {
                'current_cohort': None,
                'previous_cohort': None,
                'delta_nps': 0.0,
                'delta_csat': 0.0,
                'trend_direction': 'INSUFFICIENT_DATA',
            },
        }

    if target_cohort_month and target_cohort_month in ordered_months:
        curr_idx = ordered_months.index(target_cohort_month)
    else:
        curr_idx = len(series) - 1

    current_item = series[curr_idx]
    prev_item = series[curr_idx - 1] if curr_idx > 0 else None

    if not prev_item:
        comparison = {
            'current_cohort': current_item['cohort_month'],
            'previous_cohort': None,
            'delta_nps': 0.0,
            'delta_csat': 0.0,
            'trend_direction': 'INSUFFICIENT_DATA',
        }
    else:
        delta_nps = round(current_item['nps_score'] - prev_item['nps_score'], 2)
        delta_csat = round(current_item['avg_weighted_csat'] - prev_item['avg_weighted_csat'], 2)
        if delta_nps >= 2.0:
            direction = 'IMPROVING'
        elif delta_nps <= -2.0:
            direction = 'DECLINING'
        else:
            direction = 'STABLE'
        comparison = {
            'current_cohort': current_item['cohort_month'],
            'previous_cohort': prev_item['cohort_month'],
            'delta_nps': delta_nps,
            'delta_csat': delta_csat,
            'trend_direction': direction,
        }

    return {
        'cohorts': series,
        'comparison': comparison,
    }


def export_responses_csv(responses: Iterable[dict]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        'response_ref',
        'booking_id',
        'customer_id',
        'technician_id',
        'cohort_month',
        'appliance_category',
        'channel',
        'nps_score',
        'nps_category',
        'punctuality_rating',
        'cleanliness_rating',
        'transparency_rating',
        'explanation_clarity_rating',
        'weighted_csat_score',
        'sentiment_label',
        'moderation_status',
        'submitted_at',
    ])
    for r in responses:
        dims = r.get('dimensions') or {}
        writer.writerow([
            r.get('response_ref', ''),
            r.get('booking_id', ''),
            r.get('customer_id', ''),
            r.get('technician_id', ''),
            r.get('cohort_month', ''),
            r.get('appliance_category', ''),
            r.get('channel', ''),
            r.get('nps_score', 0),
            r.get('nps_category', ''),
            dims.get('punctuality', 0),
            dims.get('cleanliness', 0),
            dims.get('transparency', 0),
            dims.get('explanation_clarity', 0),
            f"{float(r.get('weighted_csat_score', 0.0)):.2f}",
            r.get('sentiment_label', ''),
            r.get('moderation_status', ''),
            r.get('submitted_at', ''),
        ])
    return buf.getvalue()


def export_detractors_csv(recoveries: Iterable[dict]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        'recovery_ref',
        'booking_id',
        'customer_id',
        'technician_id',
        'nps_score',
        'priority',
        'status',
        'outreach_channel',
        'compensation_inr',
        'follow_up_nps_score',
        'sla_due_at',
        'sla_breached',
        'resolved_at',
    ])
    for d in recoveries:
        writer.writerow([
            d.get('recovery_ref', ''),
            d.get('booking_id', ''),
            d.get('customer_id', ''),
            d.get('technician_id', ''),
            d.get('nps_score', 0),
            d.get('priority', ''),
            d.get('status', ''),
            d.get('outreach_channel', '') or '',
            f"{float(d.get('compensation_inr', 0.0)):.2f}",
            d.get('follow_up_nps_score', '') if d.get('follow_up_nps_score') is not None else '',
            d.get('sla_due_at', '') or '',
            d.get('sla_breached', False),
            d.get('resolved_at', '') or '',
        ])
    return buf.getvalue()
