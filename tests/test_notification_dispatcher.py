"""
FixConnect - Customer Notification Dispatcher Test Suite
Tests trilingual template rendering across English, Telugu, and Hindi
for key journey milestones (Booking confirmed, assigned, en route, OTP, warranty).
"""

import pytest
from backend.services.customer_notification_dispatcher import (
    CustomerNotificationDispatcher,
    customer_notification_dispatcher
)


class TestCustomerNotificationDispatcher:

    @pytest.fixture
    def dispatcher(self):
        return CustomerNotificationDispatcher()

    def test_render_booking_confirmed_english(self, dispatcher):
        params = {"customer_name": "Rishi", "booking_id": 99120, "appliance": "Split AC"}
        res = dispatcher.render_notification("BOOKING_CONFIRMED", "en", params)
        assert res["success"] is True
        msg = res["record"]["rendered_message"]
        assert "Namaste Rishi!" in msg
        assert "#99120" in msg

    def test_render_booking_confirmed_telugu(self, dispatcher):
        params = {"customer_name": "రిషి", "booking_id": 99120, "appliance": "ఏసీ"}
        res = dispatcher.render_notification("BOOKING_CONFIRMED", "te", params)
        assert res["success"] is True
        msg = res["record"]["rendered_message"]
        assert "నమస్తే రిషి గారు!" in msg
        assert "నిర్ధారించబడింది" in msg

    def test_render_booking_confirmed_hindi(self, dispatcher):
        params = {"customer_name": "ऋषि", "booking_id": 99120, "appliance": "एसी"}
        res = dispatcher.render_notification("BOOKING_CONFIRMED", "hi", params)
        assert res["success"] is True
        msg = res["record"]["rendered_message"]
        assert "नमस्ते ऋषि!" in msg
        assert "कन्फर्म" in msg

    def test_render_otp_handshake_all_languages(self, dispatcher):
        params = {"otp": "4921", "tech_name": "K. Venkat Rao", "appliance": "Refrigerator"}
        res_en = dispatcher.render_notification("OTP_HANDSHAKE", "en", params)
        res_te = dispatcher.render_notification("OTP_HANDSHAKE", "te", params)
        res_hi = dispatcher.render_notification("OTP_HANDSHAKE", "hi", params)

        assert "4921" in res_en["record"]["rendered_message"]
        assert "4921" in res_te["record"]["rendered_message"]
        assert "4921" in res_hi["record"]["rendered_message"]
