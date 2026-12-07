"""
Unit & API integration tests for Zone Expansion Feasibility (Domain 54).
"""

from backend.domains.zone_expansion.validators import compute_feasibility_score


def test_feasibility_score_bounds():
    assert compute_feasibility_score(100, 5, 'METRO') == 100.0
    assert compute_feasibility_score(20, 1, 'TIER_3') == 22.0


def test_zone_expansion_pincode_scoring_budget_and_golive(client, admin_headers):
    r_pin = client.post(
        '/api/zone-expansion/pincodes',
        headers=admin_headers,
        json={'pincode': '560102', 'city_name': 'Bengaluru', 'tier_class': 'METRO', 'waitlist_signups': 80, 'verified_tech_supply': 4},
    )
    assert r_pin.status_code == 201
    pin_data = r_pin.get_json()['data']
    assert pin_data['launch_stage'] == 'READY_TO_LAUNCH'
    pid = pin_data['id']

    r_bdg = client.post(
        f'/api/zone-expansion/pincodes/{pid}/budgets',
        headers=admin_headers,
        json={'marketing_budget_inr': 45000.0, 'hub_setup_inr': 80000.0, 'projected_payback_months': 5},
    )
    assert r_bdg.status_code == 201

    r_gl = client.post(
        f'/api/zone-expansion/pincodes/{pid}/go-live',
        headers=admin_headers,
        json={'spares_hub_linked': True},
    )
    assert r_gl.status_code == 201
    assert r_gl.get_json()['data']['pincode']['launch_stage'] == 'LIVE'
