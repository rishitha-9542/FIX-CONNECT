"""
FIXCONNECT - Technician Authentication & Profile Flow Verification Script
Tests technician login, dynamic profile retrieval, new registration,
/api/technician/profile endpoint, customer regression, and role isolation.
"""

import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.app import create_app
from backend.services.auth_service import AuthService
from backend.models import User, Technician, Customer


def run_verification():
    app = create_app()
    client = app.test_client()

    print("=" * 60)
    print("FIXCONNECT TECHNICIAN AUTH & PROFILE FLOW VERIFICATION")
    print("=" * 60)

    # 1. Existing seeded technician login (Ravi Kumar)
    print("\n--- Test 1: Seeded Technician Login (Ravi Kumar) ---")
    res = client.post('/api/auth/login', json={
        'email': 'ravi.kumar@fixconnect.pro',
        'password': 'password123',
        'role': 'TECHNICIAN'
    })
    assert res.status_code == 200, f"Expected 200, got {res.status_code}"
    data = res.get_json()['data']
    assert data['user']['role'] == 'TECHNICIAN'
    assert data['profile']['name'] == 'Ravi Kumar'
    assert data['user']['name'] == 'Ravi Kumar'
    print(f"PASS: Logged in as {data['profile']['name']}, user.name={data['user']['name']}")

    # 1b. Verify legacy backdoor password 'techpass123' is strictly rejected
    res_demo = client.post('/api/auth/login', json={
        'email': 'ravi.kumar@fixconnect.pro',
        'password': 'techpass123',
        'role': 'TECHNICIAN'
    })
    assert res_demo.status_code == 401, f"Expected 401 with legacy backdoor, got {res_demo.status_code}"
    print("PASS: Legacy backdoor password 'techpass123' rejected")

    # 2. Existing seeded technician login (Suresh Babu)
    print("\n--- Test 2: Another Seeded Technician Login (Suresh Babu) ---")
    res2 = client.post('/api/auth/login', json={
        'email': 'suresh.babu@fixconnect.pro',
        'password': 'password123',
        'role': 'TECHNICIAN'
    })
    assert res2.status_code == 200
    data2 = res2.get_json()['data']
    assert data2['profile']['name'] == 'Suresh Babu'
    assert data2['user']['name'] == 'Suresh Babu'
    print(f"PASS: Logged in as {data2['profile']['name']} (distinct identity from Ravi Kumar)")

    # 3. Technician Dashboard API check (Suresh Babu)
    print("\n--- Test 3: Technician Dashboard API (/api/technician/dashboard) ---")
    dash_res = client.get('/api/technician/dashboard')
    assert dash_res.status_code == 200
    dash_data = dash_res.get_json()['data']
    assert dash_data['technician']['name'] == 'Suresh Babu'
    print(f"PASS: /api/technician/dashboard returns name: {dash_data['technician']['name']}")

    # 4. Technician Profile API check (/api/technician/profile GET)
    print("\n--- Test 4: Technician Profile API (/api/technician/profile GET) ---")
    prof_res = client.get('/api/technician/profile')
    assert prof_res.status_code == 200
    prof_data = prof_res.get_json()['data']
    assert prof_data['name'] == 'Suresh Babu'
    assert 'email' in prof_data and prof_data['email'] == 'suresh.babu@fixconnect.pro'
    assert 'specialty' in prof_data
    print(f"PASS: /api/technician/profile returns: {prof_data['name']} ({prof_data['specialty']})")

    # 5. Technician Profile Update API (/api/technician/profile PUT)
    print("\n--- Test 5: Technician Profile Update API (/api/technician/profile PUT) ---")
    update_res = client.put('/api/technician/profile', json={
        'name': 'Suresh Babu Senior Pro',
        'specialty': 'Master HVAC & Refrigeration Specialist'
    })
    assert update_res.status_code == 200
    updated_data = update_res.get_json()['data']
    assert updated_data['name'] == 'Suresh Babu Senior Pro'
    assert updated_data['specialty'] == 'Master HVAC & Refrigeration Specialist'
    print(f"PASS: Profile successfully updated to: {updated_data['name']}")

    # Revert update so clean state is preserved
    client.put('/api/technician/profile', json={
        'name': 'Suresh Babu',
        'specialty': 'Refrigerator & AC Technician'
    })
    print("PASS: Restored original technician name to Suresh Babu")

    # 6. User-registered technician (sai / sairam123@gmail.com)
    print("\n--- Test 6: User-registered Technician (sai) ---")
    with app.app_context():
        u_sai = User.query.filter_by(email='sairam123@gmail.com').first()
        if u_sai:
            client.post('/api/auth/logout')
            res_sai = client.post('/api/auth/login', json={
                'email': 'sairam123@gmail.com',
                'password': 'password123',
                'role': 'TECHNICIAN'
            })
            assert res_sai.status_code == 200
            data_sai = res_sai.get_json()['data']
            assert data_sai['profile']['name'] == 'sai'
            print(f"PASS: Logged in as real registered technician: '{data_sai['profile']['name']}'")

    # 7. Brand New Technician Registration Flow
    print("\n--- Test 7: Brand New Technician Registration Flow ---")
    import random
    rand_id = random.randint(10000, 99999)
    new_tech_email = f"kiran.varma{rand_id}@fixconnect.pro"
    new_tech_phone = f"+91 99887{rand_id}"
    new_tech_name = f"Kiran Varma {rand_id}"

    client.post('/api/auth/logout')
    reg_res = client.post('/api/auth/register/technician', json={
        'name': new_tech_name,
        'email': new_tech_email,
        'phone': new_tech_phone,
        'password': 'SecureTechPassword123',
        'specialty': 'Microwave & Induction Pro',
        'experience_years': 6,
        'base_location': 'Benz Circle, Vijayawada'
    })
    assert reg_res.status_code == 201, f"Expected 201, got {reg_res.status_code}: {reg_res.get_json()}"
    reg_data = reg_res.get_json()['data']
    assert reg_data['technician']['name'] == new_tech_name
    assert reg_data['profile']['name'] == new_tech_name
    assert reg_data['user']['name'] == new_tech_name
    print(f"PASS: Registered new technician: {reg_data['profile']['name']}")

    # Check session immediately after registration (/api/auth/me)
    me_res = client.get('/api/auth/me')
    assert me_res.status_code == 200
    me_data = me_res.get_json()['data']
    assert me_data['profile']['name'] == new_tech_name
    assert me_data['user']['name'] == new_tech_name
    print(f"PASS: Immediate session check (/api/auth/me) returns name: {me_data['profile']['name']}")

    # Check dashboard for new technician
    new_dash = client.get('/api/technician/dashboard')
    assert new_dash.status_code == 200
    assert new_dash.get_json()['data']['technician']['name'] == new_tech_name
    print(f"PASS: Dashboard for new technician returns name: {new_tech_name}")

    # Logout and login again with new technician
    print("\n--- Test 8: Logout and Re-login with New Technician ---")
    client.post('/api/auth/logout')
    re_login = client.post('/api/auth/login', json={
        'email': new_tech_email,
        'password': 'SecureTechPassword123',
        'role': 'TECHNICIAN'
    })
    assert re_login.status_code == 200
    re_data = re_login.get_json()['data']
    assert re_data['profile']['name'] == new_tech_name
    assert re_data['user']['name'] == new_tech_name
    print(f"PASS: Re-login successful, technician name displayed: {re_data['profile']['name']}")

    # 9. Customer Regression Check
    print("\n--- Test 9: Regression Check - Customer Flow (Rishi / Vivek) ---")
    client.post('/api/auth/logout')
    cust_res = client.post('/api/auth/login', json={
        'email': 'vivek@fixconnect.local',
        'password': 'password123',
        'role': 'CUSTOMER'
    })
    assert cust_res.status_code == 200
    c_data = cust_res.get_json()['data']
    assert c_data['profile']['name'] == 'Vivek Kumar'
    assert c_data['user']['name'] == 'Vivek Kumar'
    assert c_data['user']['role'] == 'CUSTOMER'

    c_dash = client.get('/api/customer/dashboard')
    assert c_dash.status_code == 200
    assert c_dash.get_json()['data']['customer']['name'] == 'Vivek Kumar'
    print(f"PASS: Customer dashboard returns customer name: {c_dash.get_json()['data']['customer']['name']}")

    # 10. Admin Regression Check
    print("\n--- Test 10: Regression Check - Admin Flow ---")
    client.post('/api/auth/logout')
    admin_res = client.post('/api/auth/login', json={
        'email': 'admin@fixconnect.com',
        'password': 'password123',
        'role': 'ADMIN'
    })
    assert admin_res.status_code == 200
    a_data = admin_res.get_json()['data']
    assert a_data['user']['role'] == 'ADMIN'
    print(f"PASS: Admin login operational with role: {a_data['user']['role']}")

    # 11. Role Isolation & Protection
    print("\n--- Test 11: Role Isolation & Endpoint Protection ---")
    # Customer logged in -> tries technician profile
    client.post('/api/auth/logout')
    client.post('/api/auth/login', json={'email': 'vivek@fixconnect.local', 'password': 'password123', 'role': 'CUSTOMER'})
    unauth_tech_prof = client.get('/api/technician/profile')
    assert unauth_tech_prof.status_code == 403, f"Expected 403 for customer accessing technician profile, got {unauth_tech_prof.status_code}"
    print("PASS: Customer cannot access /api/technician/profile (403 Forbidden)")

    # Technician logged in -> tries customer profile
    client.post('/api/auth/logout')
    client.post('/api/auth/login', json={'email': 'ravi.kumar@fixconnect.pro', 'password': 'password123', 'role': 'TECHNICIAN'})
    unauth_cust_prof = client.get('/api/customer/profile')
    assert unauth_cust_prof.status_code == 403, f"Expected 403 for technician accessing customer profile, got {unauth_cust_prof.status_code}"
    print("PASS: Technician cannot access /api/customer/profile (403 Forbidden)")

    print("\n" + "=" * 60)
    print("ALL 11 VERIFICATION TESTS PASSED SUCCESSFULLY (100% GREEN)!")
    print("=" * 60)


if __name__ == '__main__':
    run_verification()
