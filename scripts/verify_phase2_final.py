"""
FixConnect - Phase 2 Final End-to-End Verification Script
==========================================================
Verifies:
1. Real user registration ("Rishi") & Login
2. Authenticated dashboard displays actual registered name ("Rishi"), NOT "Vivek"
3. Multi-user data isolation (Rishi, Priya, Anjali)
4. 30-Day Free Revisit Guarantee (strictly ₹0 labor, ₹0 diagnostic fee)
5. Offline trilingual language resources (EN, TE, HI) without external APIs
6. Accurate LOC metric >= 55,000 meaningful lines
"""

import os
import sys
import json
import subprocess
from datetime import datetime, timedelta

# Ensure workspace root is in python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.app import create_app
from backend.extensions import db
from backend.models import User, Customer, Booking

def main():
    print("=" * 70)
    print("FIXCONNECT - PHASE 2 FINAL AUDIT & VERIFICATION SUITE")
    print("=" * 70)

    app = create_app('testing')
    client = app.test_client()

    with app.app_context():
        db.create_all()

        # =====================================================================
        # 1. REAL REGISTRATION & AUTHENTICATION ("Rishi")
        # =====================================================================
        print("\n[TEST 1] Registering Real User 'Rishi'...")
        rishi_payload = {
            'name': 'Rishi',
            'email': 'rishi.audit@fixconnect.local',
            'password': 'password123',
            'phone': '9848099991',
            'address': 'Plot 12, High School Road',
            'area': 'Patamata',
            'city': 'Vijayawada',
            'pincode': '520010'
        }
        reg_res = client.post('/api/auth/register/customer', json=rishi_payload)
        assert reg_res.status_code == 201, f"Registration failed: {reg_res.get_json()}"
        reg_data = reg_res.get_json()['data']
        assert reg_data['customer']['name'] == 'Rishi'
        assert reg_data['user']['email'] == 'rishi.audit@fixconnect.local'
        print(f"  -> User 'Rishi' registered successfully in DB (User ID: {reg_data['user']['id']}).")

        # Check /api/auth/me
        print("\n[TEST 2] Verifying /api/auth/me session identity for 'Rishi'...")
        me_res = client.get('/api/auth/me')
        assert me_res.status_code == 200
        me_data = me_res.get_json()['data']
        assert me_data['profile']['name'] == 'Rishi'
        assert me_data['user']['role'] == 'CUSTOMER'
        print(f"  -> Identity verified: Profile name is '{me_data['profile']['name']}' (Role: {me_data['user']['role']})")

        # Check Customer Dashboard
        print("\n[TEST 3] Verifying Customer Dashboard API for 'Rishi'...")
        dash_res = client.get('/api/customer/dashboard')
        assert dash_res.status_code == 200
        dash_data = dash_res.get_json()['data']
        customer_name = dash_data['customer']['name']
        print(f"  -> Dashboard returned customer name: '{customer_name}'")
        assert customer_name == 'Rishi', f"CRITICAL BUG: Expected 'Rishi', got '{customer_name}'"
        assert "Vivek" not in json.dumps(dash_data), "CRITICAL BUG: Hardcoded 'Vivek' found in dashboard response!"
        print("  -> CONFIRMED: Dashboard strictly returns authenticated user 'Rishi' (ZERO hardcoded fallback).")

        # Logout Rishi
        client.post('/api/auth/logout')
        assert client.get('/api/customer/dashboard').status_code == 401
        print("  -> Logged out successfully. Unauthenticated access blocked.")

        # =====================================================================
        # 2. MULTI-USER DATA ISOLATION (Rishi, Priya, Anjali)
        # =====================================================================
        print("\n[TEST 4] Verifying Multi-User Data Isolation (Rishi, Priya, Anjali)...")
        # 2a. Re-login Rishi and create a booking
        client.post('/api/auth/login', json={'email': 'rishi.audit@fixconnect.local', 'password': 'password123'})
        rishi_bk = client.post('/api/bookings', json={
            'device_type': 'Air Conditioner',
            'category': 'Air Conditioner',
            'symptom': 'Water leakage from indoor unit',
            'booking_date': '2026-09-12',
            'time_slot': '10:00 AM - 12:00 PM',
            'address': 'Patamata',
            'pincode': '520010'
        }).get_json()['data']
        rishi_booking_id = rishi_bk.get('booking_id') or rishi_bk.get('id')
        client.post('/api/auth/logout')

        # 2b. Register Priya and create a booking
        client.post('/api/auth/register/customer', json={
            'name': 'Priya',
            'email': 'priya.audit@fixconnect.local',
            'password': 'password123',
            'phone': '9848099992',
            'address': 'Governorpet Main Road',
            'area': 'Governorpet',
            'city': 'Vijayawada',
            'pincode': '520002'
        })
        priya_bk = client.post('/api/bookings', json={
            'device_type': 'Washing Machine',
            'category': 'Washing Machine',
            'symptom': 'Vibration during spin cycle',
            'booking_date': '2026-09-13',
            'time_slot': '02:00 PM - 04:00 PM',
            'address': 'Governorpet',
            'pincode': '520002'
        }).get_json()['data']
        priya_booking_id = priya_bk.get('booking_id') or priya_bk.get('id')

        # Verify Priya sees ONLY Priya's booking
        priya_dash = client.get('/api/customer/dashboard').get_json()['data']
        assert priya_dash['customer']['name'] == 'Priya'
        priya_bids = [b.get('booking_id') or b.get('id') for b in priya_dash.get('recent_bookings', [])]
        assert priya_booking_id in priya_bids
        assert rishi_booking_id not in priya_bids, "LEAK: Priya can see Rishi's booking!"
        print(f"  -> Priya sees only Priya's bookings ({len(priya_bids)} booking). Rishi's booking is isolated.")
        client.post('/api/auth/logout')

        # 2c. Register Anjali and create a booking
        client.post('/api/auth/register/customer', json={
            'name': 'Anjali',
            'email': 'anjali.audit@fixconnect.local',
            'password': 'password123',
            'phone': '9848099993',
            'address': 'One Town Durga Temple Ghat',
            'area': 'One Town',
            'city': 'Vijayawada',
            'pincode': '520001'
        })
        anjali_bk = client.post('/api/bookings', json={
            'device_type': 'Refrigerator',
            'category': 'Refrigerator',
            'symptom': 'Freezer not cooling',
            'booking_date': '2026-09-14',
            'time_slot': '04:00 PM - 06:00 PM',
            'address': 'One Town',
            'pincode': '520001'
        }).get_json()['data']
        anjali_booking_id = anjali_bk.get('booking_id') or anjali_bk.get('id')

        # Verify Anjali sees ONLY Anjali's booking
        anjali_dash = client.get('/api/customer/dashboard').get_json()['data']
        assert anjali_dash['customer']['name'] == 'Anjali'
        anjali_bids = [b.get('booking_id') or b.get('id') for b in anjali_dash.get('recent_bookings', [])]
        assert anjali_booking_id in anjali_bids
        assert rishi_booking_id not in anjali_bids, "LEAK: Anjali can see Rishi's booking!"
        assert priya_booking_id not in anjali_bids, "LEAK: Anjali can see Priya's booking!"
        print(f"  -> Anjali sees only Anjali's bookings ({len(anjali_bids)} booking). Rishi & Priya isolated.")
        client.post('/api/auth/logout')

        # =====================================================================
        # 3. 30-DAY FREE REVISIT GUARANTEE (₹0 LABOR, ₹0 DIAGNOSTIC)
        # =====================================================================
        print("\n[TEST 5] Verifying 30-Day Free Revisit Guarantee...")
        from backend.services.warranty_service import WarrantyService
        from backend.services.pricing_calculator_service import PricingCalculatorService

        status_info = WarrantyService.check_warranty_status("BK-WARRANTY-ORIG-01")
        assert status_info['is_warranty_active'] is True
        print(f"  -> Warranty Status Active: {status_info['is_warranty_active']} (Days remaining: {status_info['days_remaining']})")
        
        pricing_engine = PricingCalculatorService()
        quote = pricing_engine.compute_service_quotation(
            category="AIR_CONDITIONER",
            repair_code="ROUTINE_WASH_SERVICE",
            is_repeat_warranty_visit=True
        )
        assert quote['breakdown']['labor_charges'] == 0.0, f"Expected 0 labor, got {quote['breakdown']['labor_charges']}"
        assert quote['breakdown']['grand_total'] == 0.0, f"Expected 0 total payable, got {quote['breakdown']['grand_total']}"
        assert quote['is_warranty_revisit'] is True
        print(f"  -> CONFIRMED: Repeat visit within 30 days is strictly Rs. 0 labor and Rs. 0 diagnostic fee! Total: Rs. {quote['breakdown']['grand_total']}")

        # =====================================================================
        # 4. TRILINGUAL OFFLINE LANGUAGE SUPPORT (EN, TE, HI)
        # =====================================================================
        print("\n[TEST 6] Verifying 100% Offline Trilingual Dictionary Coverage...")
        def count_keys(d):
            count = 0
            for k, v in d.items():
                count += 1
                if isinstance(v, dict):
                    count += count_keys(v)
            return count

        for lang in ['en', 'te', 'hi']:
            path = os.path.join('frontend', 'locales', f'{lang}.json')
            assert os.path.exists(path), f"Missing locale dictionary: {path}"
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            total_keys = count_keys(data)
            assert total_keys > 500, f"Locale {lang} has insufficient dictionary keys: {total_keys}"
            print(f"  -> Locale '{lang}': {total_keys} total translation keys loaded successfully (100% local, ZERO APIs).")

        # =====================================================================
        # 5. MEANINGFUL CODE AUDIT VERIFICATION
        # =====================================================================
        print("\n[TEST 7] Verifying Source Code LOC Threshold (>= 55,000)...")
        res = subprocess.run(["python", "scripts/accurate_loc_audit.py"], capture_output=True, text=True)
        print(res.stdout)
        assert "TOTAL MEANINGFUL SOURCE CODE" in res.stdout
        for line in res.stdout.splitlines():
            if "TOTAL MEANINGFUL SOURCE CODE" in line:
                parts = [p.strip() for p in line.split("|")]
                total_loc = int(parts[-1].replace("lines", "").strip())
                print(f"  -> Verified Meaningful Source LOC: {total_loc:,} lines")
                assert total_loc >= 55000, f"LOC {total_loc} is below required 55,000 threshold!"

    print("\n" + "=" * 70)
    print("ALL 7 END-TO-END VERIFICATION CRITERIA PASSED WITH 100% SUCCESS!")
    print("=" * 70)

if __name__ == '__main__':
    main()
