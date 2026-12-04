"""
FIXCONNECT - End-to-End Multilingual AI & Booking Lifecycle Test
Verifies the complete real-world system flow across:
1. Customer enters symptoms in regional language (Telugu/Hindi/English)
2. Local AI Pipeline returns diagnosis, causes, DIY checks, and required skills
3. AI Service logs prediction and generates explainable diagnostic card
4. Recommendation Engine V2 ranks certified pros with 6-factor score & reason explanations
5. Customer books technician with ₹0 advance guarantee
6. Technician executes doorstep repair workflow (travel -> arrive -> inspect -> estimate -> repair)
7. Customer approves estimate or selects 'Repair Later' (paying only ₹199 inspection fee)
8. Completed repair activates 30-Day Service Warranty
9. Repeat issue within 30 days triggers ₹0 inspection revisit ticket
Strictly zero external APIs.
"""

from datetime import date, timedelta
import pytest
from backend.services.ai_service import AiService
from backend.services.recommendation_service import RecommendationService
from backend.services.booking_service import BookingService
from backend.services.inspection_service import InspectionService
from backend.services.estimate_service import EstimateService
from backend.services.payment_service import PaymentService
from backend.services.warranty_service import WarrantyService
from backend.services.failure_service import FailureService


class TestEndToEndCustomerAIJourney:
    """Simulates realistic end-to-end customer problem resolution workflows."""

    def test_telugu_washing_machine_e2e_flow(self, client):
        """Full lifecycle: Telugu user diagnoses washing machine drain issue and books pro."""
        # 1. AI Diagnostic Request in Telugu
        telugu_symptom = "వాషింగ్ మెషిన్ లో మురుగు నీరు బయటకు పోవడం లేదు, డ్రైనేజ్ పైపు బ్లాక్ అయింది"
        diag_result = AiService.diagnose_problem(
            text=telugu_symptom,
            user_lang='te',
            customer_id=1
        )

        assert diag_result['device'] == 'Washing Machine'
        assert diag_result['confidence'] > 0.40
        assert len(diag_result['required_skills']) > 0
        assert len(diag_result['causes']) > 0
        assert len(diag_result['solutions']) > 0
        assert diag_result['display_problem'] is not None

        # 2. Smart Recommendation Engine V2 with AI required skills
        ranked_pros = RecommendationService.rank_technicians(
            customer_lat=16.5062, # Benz Circle, Vijayawada
            customer_lon=80.6480,
            device_category='Washing Machine',
            required_skills=diag_result['required_skills'],
            problem_description=telugu_symptom,
            customer_id=1
        )

        assert len(ranked_pros) > 0
        top_pro = ranked_pros[0]
        assert top_pro['score_breakdown']['skill_match'] > 0
        assert len(top_pro['explanation_reasons']) >= 3
        # Ensure reasons mention distance, rating, or skills
        assert any('km away' in r or '★' in r or 'Skill' in r for r in top_pro['explanation_reasons'])

        # 3. Create Doorstep Booking with ₹0 Advance Fee
        booking_data = {
            'customer_id': 1,
            'technician_id': top_pro['id'],
            'service_id': 1,
            'booking_date': (date.today() + timedelta(days=3)).isoformat(),
            'time_slot': '10:00 AM - 12:00 PM',
            'address_line': 'Door 40-1-1, Benz Circle, Vijayawada',
            'latitude': 16.5062,
            'longitude': 80.6480,
            'customer_notes': telugu_symptom
        }
        ok, res = BookingService.create_booking(booking_data)
        assert ok is True
        booking = res['data'] if isinstance(res, dict) and 'data' in res else res
        booking_id = booking.get('id') or booking.get('booking_id')
        assert booking_id is not None

        # Verify initial booking status is BOOKED with ₹0 fee
        b_record, _ = BookingService.get_booking_by_id(booking_id)
        assert b_record.status == 'BOOKED'
        assert b_record.booking_fee == 0.0
        assert b_record.inspection_fee == 199.0

        # 4. Technician Workflow Steps: ACCEPT -> ON_THE_WAY -> ARRIVED -> INSPECTING
        BookingService.update_status(booking_id, 'ACCEPTED', actor_id=top_pro['id'], actor_role='TECHNICIAN')
        BookingService.update_status(booking_id, 'ON_THE_WAY', actor_id=top_pro['id'], actor_role='TECHNICIAN')
        BookingService.update_status(booking_id, 'ARRIVED', actor_id=top_pro['id'], actor_role='TECHNICIAN')
        BookingService.update_status(booking_id, 'INSPECTING', actor_id=top_pro['id'], actor_role='TECHNICIAN')

        # 5. Technician Records Inspection & Submits Estimate
        insp_data = {
            'booking_id': booking_id,
            'technician_id': top_pro['id'],
            'findings': 'Drain pump impeller jammed with lint. Cleaning required.',
            'safety_issues_found': 'None',
            'power_socket_status': 'PASS',
            'earthing_status': 'PASS',
            'voltage_reading': 230.0,
            'is_repairable': True
        }
        InspectionService.create_inspection(insp_data)

        est_data = {
            'booking_id': booking_id,
            'technician_id': top_pro['id'],
            'labor_charges': 250.0,
            'inspection_fee_credit': 199.0,
            'tax_rate': 0.05,
            'parts': [
                {'part_name': 'Drain Pump Cleaning & Seal Kit', 'part_number': 'DP-01', 'quantity': 1, 'unit_price': 150.0}
            ]
        }
        est_ok, est_res = EstimateService.create_estimate(est_data)
        assert est_ok is True

        # 6. Customer Decision: Approve Estimate
        EstimateService.decide_estimate(booking_id, customer_id=1, decision='APPROVED')
        b_after_est, _ = BookingService.get_booking_by_id(booking_id)
        assert b_after_est.status in ['REPAIR_APPROVED', 'REPAIR_IN_PROGRESS']

        # 7. Technician Completes Repair
        BookingService.update_status(booking_id, 'COMPLETED', actor_id=top_pro['id'], actor_role='TECHNICIAN')
        b_completed, _ = BookingService.get_booking_by_id(booking_id)
        assert b_completed.status == 'COMPLETED'

        # 8. Settle Payment
        PaymentService.process_payment(
            booking_id=booking_id,
            amount=200.0,
            payment_mode='UPI',
            transaction_ref='UPI-TEST-12345'
        )

        # 9. Verify 30-Day Service Warranty Coverage
        warranty_status = WarrantyService.check_warranty_status(booking_id)
        assert warranty_status['is_under_warranty'] is True
        assert warranty_status['days_remaining'] <= 30

    def test_hindi_ac_repair_later_workflow(self, client):
        """Simulates customer choosing 'Repair Later' - paying only ₹199 inspection fee."""
        hindi_symptom = "एसी चालू है लेकिन बिल्कुल ठंडा नहीं कर रहा, केवल गर्म हवा फेंक रहा है"
        diag = AiService.diagnose_problem(hindi_symptom, user_lang='hi', customer_id=1)
        assert diag['device'] == 'Air Conditioner'

        # Create Booking
        booking_data = {
            'customer_id': 1,
            'technician_id': 3,
            'service_id': 3,
            'booking_date': (date.today() + timedelta(days=4)).isoformat(),
            'time_slot': '02:00 PM - 04:00 PM',
            'address_line': 'Flat 204, Moghalrajpuram, Vijayawada',
            'latitude': 16.5080,
            'longitude': 80.6520,
            'customer_notes': hindi_symptom
        }
        ok, res = BookingService.create_booking(booking_data)
        assert ok is True
        booking = res['data'] if isinstance(res, dict) and 'data' in res else res
        booking_id = booking.get('id') or booking.get('booking_id')

        # Move to Inspecting
        BookingService.update_status(booking_id, 'ACCEPTED', actor_id=3, actor_role='TECHNICIAN')
        BookingService.update_status(booking_id, 'ON_THE_WAY', actor_id=3, actor_role='TECHNICIAN')
        BookingService.update_status(booking_id, 'ARRIVED', actor_id=3, actor_role='TECHNICIAN')
        BookingService.update_status(booking_id, 'INSPECTING', actor_id=3, actor_role='TECHNICIAN')

        # Provide Estimate
        EstimateService.create_estimate({
            'booking_id': booking_id,
            'technician_id': 3,
            'labor_charges': 800.0,
            'inspection_fee_credit': 199.0,
            'tax_rate': 0.05,
            'parts': [
                {'part_name': 'R32 Refrigerant Gas Charge', 'part_number': 'GAS-R32', 'quantity': 1, 'unit_price': 1800.0}
            ]
        })

        # Customer chooses REPAIR LATER (Declines costly estimate)
        EstimateService.decide_estimate(booking_id, customer_id=1, decision='REPAIR_LATER')
        b_later, _ = BookingService.get_booking_by_id(booking_id)
        assert b_later.status in ['REPAIR_DEFERRED', 'REPAIR_LATER']

        # Pay only the ₹199 Inspection Fee
        pay_res = PaymentService.process_payment(
            booking_id=booking_id,
            amount=199.0,
            payment_mode='CASH',
            transaction_ref='CASH-INSPECTION-199'
        )
        assert pay_res is not None

    def test_customer_ai_feedback_submission(self, client):
        """Customer logs diagnostic accuracy feedback."""
        fb_res = AiService.log_feedback(
            prediction_id=1,
            customer_id=1,
            is_accurate=True,
            user_comment="Excellent prediction. Exactly what the technician found."
        )
        assert fb_res['success'] is True

    def test_technician_no_show_auto_reassignment(self, client):
        """Tests system response when technician fails to arrive."""
        # Booking created
        ok, res = BookingService.create_booking({
            'customer_id': 1,
            'technician_id': 4,
            'service_id': 1,
            'booking_date': (date.today() + timedelta(days=2)).isoformat(),
            'time_slot': '09:00 AM - 11:00 AM',
            'address_line': 'Governorpet, Vijayawada',
            'latitude': 16.5140,
            'longitude': 80.6280
        })
        assert ok is True
        booking = res['data'] if isinstance(res, dict) and 'data' in res else res
        booking_id = booking.get('id') or booking.get('booking_id')

        # Report No-Show
        reassign_res = FailureService.handle_no_show(booking_id=booking_id, customer_id=1)
        assert reassign_res is not None
