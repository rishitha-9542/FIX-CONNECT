"""
API integration tests for Customer Referral Tiers (Domain 63).
"""


def test_referral_tier_anti_fraud_attribution_and_two_sided_payout(client, admin_headers, customer_headers):
    r_tier = client.post(
        '/api/referral-tiers/tiers',
        headers=admin_headers,
        json={'tier_code': 'SILVER_AMB', 'title': 'Silver Home Ambassador', 'min_verified_referrals': 1, 'referrer_reward_inr': 250.0, 'referee_reward_inr': 150.0},
    )
    assert r_tier.status_code == 201

    r_link = client.post('/api/referral-tiers/links', headers=customer_headers, json={'customer_id': 1})
    assert r_link.status_code == 201
    code = r_link.get_json()['data']['referral_code']

    # Self-referral blocked 422
    r_self = client.post('/api/referral-tiers/claim', headers=customer_headers, json={'referral_code': code, 'referee_customer_id': 1, 'device_hash': 'DEV-1'})
    assert r_self.status_code == 422

    # Valid invite attribution + first-job settlement credits both sides & promotes tier
    r_ok = client.post('/api/referral-tiers/claim', headers=customer_headers, json={'referral_code': code, 'referee_customer_id': 201, 'device_hash': 'DEV-201'})
    assert r_ok.status_code == 201
    attr_id = r_ok.get_json()['data']['id']

    r_set = client.post(f'/api/referral-tiers/attributions/{attr_id}/settle', headers=customer_headers)
    assert r_set.status_code == 200
    sdata = r_set.get_json()['data']
    assert sdata['link']['tier_code'] == 'SILVER_AMB'
    assert sdata['link']['total_earned_inr'] == 250.0
    assert len(sdata['credits']) == 2

    # Reusing same device hash on a different customer triggers BLOCKED_FRAUD
    r_dup = client.post('/api/referral-tiers/claim', headers=customer_headers, json={'referral_code': code, 'referee_customer_id': 202, 'device_hash': 'DEV-201'})
    assert r_dup.status_code == 201 and r_dup.get_json()['data']['status'] == 'BLOCKED_FRAUD'
