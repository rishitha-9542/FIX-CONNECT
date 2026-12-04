"""
Unit tests for Communications Templates Engine:
TRAI 19-digit DLT validation, strict {{var}} rendering, GSM-7/UCS-2 SMS segments,
weighted deterministic A/B selection, PII masking, and CTR/delivery analytics.
"""

from types import SimpleNamespace
import pytest

from backend.domains.comms_templates.template_engine import (
    CommsTemplateError,
    compute_sms_segments,
    compute_variant_analytics,
    extract_placeholders,
    mask_recipient,
    select_ab_variant,
    strict_render_template,
    validate_dlt_template_id,
)


def test_trai_dlt_19_digit_validation():
    valid_id = "1107161234567890123"
    assert validate_dlt_template_id("SMS", valid_id) == valid_id
    assert validate_dlt_template_id("EMAIL", None) is None
    assert validate_dlt_template_id("WHATSAPP", "") is None

    for bad in (None, "", "123456789012345678", "12345678901234567890", "110716123456789012A"):
        with pytest.raises(CommsTemplateError):
            validate_dlt_template_id("SMS", bad)

    with pytest.raises(CommsTemplateError):
        validate_dlt_template_id("EMAIL", "12345")


def test_placeholder_extraction_and_syntax_guards():
    vars_found = extract_placeholders(
        "Hi {{ customer_name }}, booking {{booking_code}} OTP is {{otp}}. Thanks {{customer_name}}!"
    )
    assert vars_found == ["customer_name", "booking_code", "otp"]

    for bad_tpl in ("Hi {{123bad}}", "Hello {{name", "Hello name}}", "Hi {{ }}"):
        with pytest.raises(CommsTemplateError):
            extract_placeholders(bad_tpl)


def test_strict_render_escaping_missing_vars_and_sms_segment_limit():
    # Missing / blank variable rejected
    with pytest.raises(CommsTemplateError):
        strict_render_template(
            "Hi {{customer_name}}, OTP {{otp}}",
            {"customer_name": "Ravi", "otp": "   "},
            channel="SMS",
        )

    # Required var outside body also enforced
    with pytest.raises(CommsTemplateError):
        strict_render_template(
            "Hi {{customer_name}}",
            {"customer_name": "Ravi"},
            channel="WHATSAPP",
            required_vars=["booking_code"],
        )

    # EMAIL escapes HTML in variables; SMS stays plaintext
    email_out = strict_render_template(
        "<p>Hi {{customer_name}}, issue: {{notes}}</p>",
        {"customer_name": "Asha", "notes": "<script>alert(1)</script>"},
        channel="EMAIL",
        subject_line="Update for {{customer_name}}",
    )
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in email_out["rendered_body"]
    assert email_out["rendered_subject"] == "Update for Asha"

    # GSM-7 > 4 segments (> 612 chars) rejected for SMS
    long_msg = "A" * 620
    with pytest.raises(CommsTemplateError, match="exceeds maximum 4 segments"):
        strict_render_template("Alert: {{msg}}", {"msg": long_msg}, channel="SMS")

    # UCS-2 (Hindi/Telugu) segment boundary: 4 * 67 = 268 chars max
    ucs2_ok = compute_sms_segments("नमस्ते " * 10)
    assert ucs2_ok["encoding"] == "UCS-2"
    assert ucs2_ok["segment_count"] <= 4

    with pytest.raises(CommsTemplateError, match="exceeds maximum 4 segments"):
        strict_render_template("संदेश: {{msg}}", {"msg": "अ" * 270}, channel="SMS")


def test_weighted_deterministic_ab_selector():
    v_a = SimpleNamespace(id=1, variant_label="CONTROL_A", traffic_weight_pct=75, is_active=True)
    v_b = SimpleNamespace(id=2, variant_label="VARIANT_B", traffic_weight_pct=25, is_active=True)
    v_off = SimpleNamespace(id=3, variant_label="VARIANT_B", traffic_weight_pct=100, is_active=False)

    # Deterministic for identical seed
    first = select_ab_variant([v_b, v_a, v_off], "booking-9901")
    second = select_ab_variant([v_a, v_b], "booking-9901")
    assert first.id == second.id

    # Statistical adherence across 400 seeds (~75% / ~25%)
    picks = {"CONTROL_A": 0, "VARIANT_B": 0}
    for i in range(400):
        picked = select_ab_variant([v_a, v_b], f"seed-{i}")
        picks[picked.variant_label] += 1
    assert 250 <= picks["CONTROL_A"] <= 350
    assert 50 <= picks["VARIANT_B"] <= 150

    with pytest.raises(CommsTemplateError):
        select_ab_variant([v_off], "any-seed")


def test_mask_recipient_and_analytics_decimal_math():
    assert mask_recipient("+919876543210", "SMS") == "********3210"
    assert mask_recipient("ananya.rao@example.com", "EMAIL") == "an***@example.com"
    assert mask_recipient("fcm_token_99887766", "PUSH") == "fcm_****7766"

    v1 = SimpleNamespace(
        id=1,
        variant_ref="VAR-A",
        language="en",
        variant_label="CONTROL_A",
        version_num=1,
        traffic_weight_pct=50,
        is_active=True,
        sent_count=100,
        delivered_count=80,
        clicked_count=10,
    )
    v2 = SimpleNamespace(
        id=2,
        variant_ref="VAR-B",
        language="en",
        variant_label="VARIANT_B",
        version_num=1,
        traffic_weight_pct=50,
        is_active=True,
        sent_count=100,
        delivered_count=90,
        clicked_count=27,
    )
    v_zero = SimpleNamespace(
        id=3,
        variant_ref="VAR-Z",
        language="hi",
        variant_label="CONTROL_A",
        version_num=1,
        traffic_weight_pct=100,
        is_active=True,
        sent_count=0,
        delivered_count=0,
        clicked_count=0,
    )

    stats = compute_variant_analytics([v1, v2, v_zero])
    assert stats["winning_variant_ref"] == "VAR-B"
    assert stats["variants"][0]["delivery_rate_pct"] == 80.0
    assert stats["variants"][0]["ctr_pct"] == 12.5
    assert stats["variants"][1]["delivery_rate_pct"] == 90.0
    assert stats["variants"][1]["ctr_pct"] == 30.0
    assert stats["variants"][2]["ctr_pct"] == 0.0
    assert stats["totals"]["sent_count"] == 200
    assert stats["totals"]["delivered_count"] == 170
    assert stats["totals"]["clicked_count"] == 37
    assert stats["totals"]["delivery_rate_pct"] == 85.0
    assert stats["totals"]["ctr_pct"] == 21.76
