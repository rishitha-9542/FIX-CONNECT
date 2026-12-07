"""
API integration tests for Domain 38 (/api/subscriptions).
"""


def test_subscription_lifecycle_benefit_upgrade_and_dunning(client, admin_headers, customer_headers):
    r_silver = client.post(
        '/api/subscriptions/plans',
        headers=admin_headers,
        json={
            'plan_code': 'FC-SIL-38',
            'plan_name': 'Silver Appliance Care',
            'tier': 'SILVER',
            'billing_cycle': 'ANNUAL',
            'price_inr': 999,
            'free_inspections_quota': 1,
            'annual_coverage_cap_inr': 2500,
            'labor_discount_pct': 10,
            'priority_sla_hours': 6,
        },
    )
    assert r_silver.status_code == 201
    silver_id = r_silver.get_json()['data']['id']

    r_gold = client.post(
        '/api/subscriptions/plans',
        headers=admin_headers,
        json={
            'plan_code': 'FC-GLD-38',
            'plan_name': 'Gold Concierge Care',
            'tier': 'GOLD',
            'billing_cycle': 'ANNUAL',
            'price_inr': 1999,
            'free_inspections_quota': 5,
            'annual_coverage_cap_inr': 6000,
            'labor_discount_pct': 20,
            'priority_sla_hours': 2,
        },
    )
    assert r_gold.status_code == 201
    gold_id = r_gold.get_json()['data']['id']

    r_enroll = client.post(
        '/api/subscriptions/enroll',
        headers=customer_headers,
        json={'customer_id': 1, 'plan_id': silver_id},
    )
    assert r_enroll.status_code == 201
    sub_id = r_enroll.get_json()['data']['id']

    # First free inspection succeeds (INR 199 waived)
    r_red1 = client.post(
        f'/api/subscriptions/{sub_id}/redeem',
        headers=customer_headers,
        json={'booking_id': 101, 'benefit_type': 'INSPECTION_FEE_WAIVER', 'base_amount_inr': 199},
    )
    assert r_red1.status_code == 201
    assert r_red1.get_json()['data']['calculation']['discount_inr'] == 199.0

    # Second inspection exceeds Silver quota of 1 -> 422
    r_red2 = client.post(
        f'/api/subscriptions/{sub_id}/redeem',
        headers=customer_headers,
        json={'booking_id': 102, 'benefit_type': 'INSPECTION_FEE_WAIVER', 'base_amount_inr': 199},
    )
    assert r_red2.status_code == 422

    # Upgrade to Gold unlocks additional inspections + labor discount
    r_upg = client.post(
        f'/api/subscriptions/{sub_id}/upgrade',
        headers=customer_headers,
        json={'new_plan_id': gold_id, 'days_remaining': 200},
    )
    assert r_upg.status_code == 200
    assert r_upg.get_json()['data']['proration']['net_upgrade_payable_inr'] > 0

    # Dunning & recovery cycle
    r_dun = client.post(f'/api/subscriptions/{sub_id}/dunning/trigger', headers=admin_headers)
    assert r_dun.status_code == 201
    assert r_dun.get_json()['data']['subscription']['status'] == 'PAST_DUE'

    r_rec = client.post(f'/api/subscriptions/{sub_id}/recover', headers=customer_headers)
    assert r_rec.status_code == 200
    assert r_rec.get_json()['data']['status'] == 'ACTIVE'

    r_ov = client.get('/api/subscriptions/overview', headers=admin_headers)
    assert r_ov.status_code == 200
    assert r_ov.get_json()['data']['kpis']['member_savings_inr'] == 199.0
