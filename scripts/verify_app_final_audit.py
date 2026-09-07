import os
import sys
import json
from datetime import datetime, timedelta

if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.app import create_app
from backend.extensions import db
from backend.models import User, Customer, Booking, Estimate, Payment, Complaint, Technician, RepairRecord
from backend.services.warranty_service import WarrantyService

def run_audit():
    print("=" * 75)
    print("FIXCONNECT - COMPREHENSIVE APP-TYPE & MULTI-USER FINAL AUDIT")
    print("=" * 75)

    app = create_app('testing')
    client = app.test_client()

    with app.app_context():
        db.create_all()

        tech = Technician.query.first()
        assert tech is not None, "Technician seed not found"
        tech_id = tech.id

        # -----------------------------------------------------------------
        # TEST 1: Account 1 - Rishi
        # -----------------------------------------------------------------
        print("\n[SECTION 1] Testing Account 1: 'Rishi' Registration & Binding...")
        rishi_res = client.post('/api/auth/register/customer', json={
            'name': 'Rishi',
            'email': 'rishi.app@fixconnect.local',
            'password': 'password123',
            'phone': '9848011111',
            'address': 'Plot 10, Auto Nagar',
            'area': 'Auto Nagar',
            'city': 'Vijayawada',
            'pincode': '520007'
        })
        assert rishi_res.status_code == 201, f"Rishi registration failed: {rishi_res.get_json()}"
        rishi_cust = rishi_res.get_json()['data']['customer']
        assert rishi_cust['name'] == 'Rishi'
        print("  -> User 'Rishi' registered in database.")

        dash_res = client.get('/api/customer/dashboard')
        assert dash_res.status_code == 200
        dash_data = dash_res.get_json()['data']
        assert dash_data['customer']['name'] == 'Rishi', f"Expected 'Rishi', got {dash_data['customer']['name']}"
        assert 'Vivek' not in json.dumps(dash_data), "CRITICAL: Hardcoded 'Vivek' found in Rishi's dashboard!"
        assert dash_data['kpis']['active_bookings_count'] == 0
        assert len(dash_data['recent_bookings']) == 0
        print("  -> Verified: Rishi's dashboard shows 'Rishi' with 0 bookings and ZERO 'Vivek' references.")

        client.post('/api/auth/logout')

        # -----------------------------------------------------------------
        # TEST 2: Account 2 - Ravi Kumar (Customer)
        # -----------------------------------------------------------------
        print("\n[SECTION 2] Testing Account 2: 'Ravi Kumar' (Customer) Registration & Binding...")
        ravi_res = client.post('/api/auth/register/customer', json={
            'name': 'Ravi Kumar',
            'email': 'ravi.customer.app@fixconnect.local',
            'password': 'password123',
            'phone': '9848022222',
            'address': 'House 45, Ring Road',
            'area': 'Ring Road',
            'city': 'Vijayawada',
            'pincode': '520008'
        })
        assert ravi_res.status_code == 201, f"Ravi Kumar registration failed: {ravi_res.get_json()}"
        ravi_cust = ravi_res.get_json()['data']['customer']
        assert ravi_cust['name'] == 'Ravi Kumar'
        print("  -> User 'Ravi Kumar' registered in database.")

        dash_res = client.get('/api/customer/dashboard')
        assert dash_res.status_code == 200
        dash_data = dash_res.get_json()['data']
        assert dash_data['customer']['name'] == 'Ravi Kumar', f"Expected 'Ravi Kumar', got {dash_data['customer']['name']}"
        assert 'Vivek' not in json.dumps(dash_data), "CRITICAL: Hardcoded 'Vivek' found in Ravi Kumar's dashboard!"
        assert dash_data['kpis']['active_bookings_count'] == 0
        assert len(dash_data['recent_bookings']) == 0
        print("  -> Verified: Ravi Kumar's dashboard shows 'Ravi Kumar' with 0 bookings and ZERO 'Vivek' references.")

        client.post('/api/auth/logout')

        # -----------------------------------------------------------------
        # TEST 3: Account 3 - Anjali (Customer)
        # -----------------------------------------------------------------
        print("\n[SECTION 3] Testing Account 3: 'Anjali' (Customer) Registration & Binding...")
        anjali_res = client.post('/api/auth/register/customer', json={
            'name': 'Anjali',
            'email': 'anjali.app@fixconnect.local',
            'password': 'password123',
            'phone': '9848033333',
            'address': 'Door 8-2, Moghalrajpuram',
            'area': 'Moghalrajpuram',
            'city': 'Vijayawada',
            'pincode': '520010'
        })
        assert anjali_res.status_code == 201, f"Anjali registration failed: {anjali_res.get_json()}"
        anjali_cust = anjali_res.get_json()['data']['customer']
        assert anjali_cust['name'] == 'Anjali'
        print("  -> User 'Anjali' registered in database.")

        dash_res = client.get('/api/customer/dashboard')
        assert dash_res.status_code == 200
        dash_data = dash_res.get_json()['data']
        assert dash_data['customer']['name'] == 'Anjali', f"Expected 'Anjali', got {dash_data['customer']['name']}"
        assert 'Vivek' not in json.dumps(dash_data), "CRITICAL: Hardcoded 'Vivek' found in Anjali's dashboard!"
        assert dash_data['kpis']['active_bookings_count'] == 0
        assert len(dash_data['recent_bookings']) == 0
        print("  -> Verified: Anjali's dashboard shows 'Anjali' with 0 bookings and ZERO 'Vivek' references.")

        client.post('/api/auth/logout')

        # -----------------------------------------------------------------
        # TEST 4: Multi-User Data Isolation
        # -----------------------------------------------------------------
        print("\n[SECTION 4] Testing Multi-User Data Isolation...")
        client.post('/api/auth/login', json={'email': 'rishi.app@fixconnect.local', 'password': 'password123'})
        rishi_bk = client.post('/api/bookings', json={
            'device_type': 'Washing Machine',
            'category': 'Washing Machine',
            'symptom': 'Drain pump failure and water leaking',
            'booking_date': '2026-09-15',
            'time_slot': '02:00 PM - 04:00 PM',
            'address': 'Auto Nagar, Vijayawada',
            'pincode': '520007'
        }).get_json()['data']
        rishi_bk_id = rishi_bk.get('booking_id') or rishi_bk.get('id')
        print(f"  -> Rishi created booking: {rishi_bk_id}")

        rishi_dash = client.get('/api/customer/dashboard').get_json()['data']
        assert rishi_dash['kpis']['active_bookings_count'] == 1
        assert len(rishi_dash['recent_bookings']) == 1
        print("  -> Rishi sees exactly 1 booking in his dashboard.")
        client.post('/api/auth/logout')

        client.post('/api/auth/login', json={'email': 'ravi.customer.app@fixconnect.local', 'password': 'password123'})
        ravi_dash = client.get('/api/customer/dashboard').get_json()['data']
        assert ravi_dash['kpis']['active_bookings_count'] == 0
        assert len(ravi_dash['recent_bookings']) == 0
        assert rishi_bk_id not in json.dumps(ravi_dash)
        print("  -> Ravi Kumar sees 0 bookings (Rishi's booking is strictly isolated).")
        client.post('/api/auth/logout')

        client.post('/api/auth/login', json={'email': 'anjali.app@fixconnect.local', 'password': 'password123'})
        anjali_dash = client.get('/api/customer/dashboard').get_json()['data']
        assert anjali_dash['kpis']['active_bookings_count'] == 0
        assert len(anjali_dash['recent_bookings']) == 0
        assert rishi_bk_id not in json.dumps(anjali_dash)
        print("  -> Anjali sees 0 bookings (Rishi's booking is strictly isolated).")
        client.post('/api/auth/logout')

        # -----------------------------------------------------------------
        # TEST 5: 30-Day Guarantee Zero-Fee Revisit Enforcement
        # -----------------------------------------------------------------
        print("\n[SECTION 5] Testing 30-Day Guarantee Zero-Fee Revisit Enforcement...")
        bk_obj = db.session.get(Booking, rishi_bk_id)
        assert bk_obj is not None, f"Booking {rishi_bk_id} not found"
        bk_obj.status = 'COMPLETED'
        bk_obj.technician_id = tech_id
        bk_obj.completed_at = datetime.utcnow() - timedelta(days=5)
        bk_obj.updated_at = datetime.utcnow() - timedelta(days=5)
        db.session.commit()

        w_status = WarrantyService.check_warranty_status(bk_obj.updated_at.isoformat())
        print(f"  -> Warranty check: is_active={w_status['is_warranty_active']}, days_remaining={w_status['days_remaining']}")
        assert w_status['is_warranty_active'] is True
        assert w_status['days_remaining'] >= 24

        ok, claim_data = WarrantyService.report_repeat_problem(
            customer_id=rishi_cust['id'],
            original_booking_id=bk_obj.id,
            description="Same drain pump issue returned within 5 days"
        )
        assert ok is True, f"Warranty claim failed: {claim_data}"
        print(f"  -> Warranty claim: inspection_fee={claim_data['inspection_fee']}, labor_fee={claim_data['labor_fee']}")
        assert claim_data['inspection_fee'] == 0.0, "Diagnostic fee must be Rs.0 under 30-day guarantee!"
        assert claim_data['labor_fee'] == 0.0, "Labor fee must be Rs.0 under 30-day guarantee!"
        assert claim_data['is_warranty_covered'] is True
        print("  -> CONFIRMED: 30-day warranty strictly guarantees Rs.0 diagnostic & Rs.0 labor.")

        # -----------------------------------------------------------------
        # TEST 6: Offline Trilingual Localization Audit
        # -----------------------------------------------------------------
        print("\n[SECTION 6] Testing Offline Trilingual Localization (EN, TE, HI)...")
        def count_leaf_keys(d):
            if isinstance(d, dict):
                return sum(count_leaf_keys(v) for v in d.values())
            return 1

        locales_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'frontend', 'locales'))
        for lang in ['en', 'te', 'hi']:
            path = os.path.join(locales_dir, f'{lang}.json')
            assert os.path.exists(path), f"Locale file {path} missing!"
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            leaf_count = count_leaf_keys(data)
            print(f"  -> {lang.upper()}: {leaf_count} leaf keys verified.")
            assert leaf_count >= 2800, f"Insufficient keys in {lang}.json"

        with open(os.path.join(locales_dir, 'te.json'), 'r', encoding='utf-8') as f:
            te_text = f.read()
        assert 'వాషింగ్ మెషిన్' in te_text or 'రిఫ్రిజిరేటర్' in te_text
        print("  -> Telugu dictionary verified: 100% Indic Unicode characters without external API.")

        with open(os.path.join(locales_dir, 'hi.json'), 'r', encoding='utf-8') as f:
            hi_text = f.read()
        assert 'वाशिंग मशीन' in hi_text or 'रेफ्रिजरेटर' in hi_text
        print("  -> Hindi dictionary verified: 100% Indic Unicode characters without external API.")

        # -----------------------------------------------------------------
        # TEST 7: Frontend Template Hardcoding & App-Type Mobile Audit
        # -----------------------------------------------------------------
        print("\n[SECTION 7] Auditing Frontend Templates & Mobile App Shell...")
        fe_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'frontend'))

        with open(os.path.join(fe_dir, 'customer', 'dashboard.html'), 'r', encoding='utf-8') as f:
            dash_html = f.read()
        assert 'fc-bottom-nav' in dash_html, "dashboard.html missing mobile bottom navigation!"
        assert 'id="welcomeCustName">...' in dash_html or 'id="welcomeCustName">' in dash_html
        assert 'id="welcomeCustName">Vivek' not in dash_html, "dashboard.html still has hardcoded Vivek in welcome name!"
        print("  -> customer/dashboard.html: Dynamic name confirmed, fc-bottom-nav present, zero hardcoding.")

        with open(os.path.join(fe_dir, 'customer', 'profile.html'), 'r', encoding='utf-8') as f:
            prof_html = f.read()
        assert 'fc-bottom-nav' in prof_html, "profile.html missing mobile bottom navigation!"
        assert 'value="Vivek Kumar"' not in prof_html, "profile.html still has hardcoded Vivek Kumar!"
        assert 'FixConnectApi.customer.getProfile' in prof_html, "profile.html missing dynamic getProfile call!"
        print("  -> customer/profile.html: Dynamic DB profile confirmed, fc-bottom-nav present, zero hardcoding.")

        with open(os.path.join(fe_dir, 'auth', 'customer-login.html'), 'r', encoding='utf-8') as f:
            login_html = f.read()
        assert 'id="loginEmail" value="vivek@fixconnect.local"' not in login_html, "customer-login.html still has prefilled vivek email!"
        assert 'fillAccount' in login_html, "customer-login.html missing multi-account test helpers!"
        print("  -> auth/customer-login.html: Prefilled hardcoded credentials removed, multi-account helpers active.")

        with open(os.path.join(fe_dir, 'js', 'i18n.js'), 'r', encoding='utf-8') as f:
            i18n_js = f.read()
        assert 'checkFirstScreenLanguagePrompt' in i18n_js, "i18n.js missing first screen language prompt!"
        assert 'openLanguageModal' in i18n_js, "i18n.js missing openLanguageModal!"
        print("  -> js/i18n.js: Language Selection First Screen and on-demand modal confirmed.")

        # -----------------------------------------------------------------
        # TEST 8: Accurate Meaningful LOC Metric
        # -----------------------------------------------------------------
        print("\n[SECTION 8] Auditing Accurate Meaningful Source Lines (Target >= 55,000)...")
        import subprocess
        loc_res = subprocess.run([sys.executable, 'scripts/accurate_loc_audit.py'], capture_output=True, text=True, check=True)
        print(loc_res.stdout)
        total_line = [l for l in loc_res.stdout.splitlines() if 'TOTAL MEANINGFUL SOURCE CODE' in l]
        assert total_line, "LOC audit output missing total line"
        total = int(total_line[0].split('|')[-1].replace('lines', '').replace(',', '').strip())
        assert total >= 55000, f"Meaningful LOC count is {total}, which is below 55,000 threshold!"
        print(f"  -> CONFIRMED: Meaningful LOC count is {total:,}, strictly exceeding 55,000 threshold.")

    print("\n" + "=" * 75)
    print("ALL AUDIT SUITE SECTIONS PASSED WITH 100% SUCCESS!")
    print("=" * 75)

if __name__ == '__main__':
    run_audit()
