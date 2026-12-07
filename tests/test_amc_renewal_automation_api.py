"""
Unit & API integration tests for AMC Renewal Automation (Domain 60).
"""

from backend.domains.amc_renewal_automation.validators import calculate_renewal_quote


def test_renewal_quote_combines_early_bird_and_multi_unit_bonus():
    q = calculate_renewal_quote(
        base_renewal_inr=2000.0,
        appliance_count=3,
        days_to_expiry=20,
        min_appliances=2,
        early_bird_days=15,
        loyalty_discount_pct=10.0,
        multi_unit_bonus_pct=5.0,
    )
    assert q['discount_pct'] == 15.0
    assert q['quoted_total_inr'] == 1700.0


def test_amc_renewal_candidate_quote_and_conversion(client, admin_headers, customer_headers):
    r_rule = client.post(
        '/api/amc-renewals/rules',
        headers=admin_headers,
        json={'rule_code': 'AMC-EB-60', 'min_appliances': 2, 'early_bird_days': 15, 'loyalty_discount_pct': 10.0, 'multi_unit_bonus_pct': 10.0},
    )
    assert r_rule.status_code == 201
    rid = r_rule.get_json()['data']['id']

    r_cand = client.post(
        '/api/amc-renewals/candidates',
        headers=customer_headers,
        json={'customer_id': 1, 'contract_ref': 'AMC-2025-99', 'appliance_count': 2, 'days_to_expiry': 20, 'base_renewal_inr': 3000.0},
    )
    assert r_cand.status_code == 201
    cid = r_cand.get_json()['data']['id']

    r_q = client.post(f'/api/amc-renewals/candidates/{cid}/quote', headers=customer_headers, json={'rule_id': rid})
    assert r_q.status_code == 201
    qdata = r_q.get_json()['data']
    assert qdata['discount_pct'] == 20.0
    assert qdata['quoted_total_inr'] == 2400.0

    r_acc = client.post(f"/api/amc-renewals/quotes/{qdata['id']}/accept", headers=customer_headers, json={'payment_ref': 'UPI-9921'})
    assert r_acc.status_code == 200 and r_acc.get_json()['data']['conversion']['collected_inr'] == 2400.0
