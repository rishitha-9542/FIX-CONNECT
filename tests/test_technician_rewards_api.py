"""
Unit & API integration tests for Technician Rewards (Domain 52).
"""

from backend.domains.technician_rewards.validators import qualifies_for_tier


def test_tier_qualification_rules():
    tier = {'min_monthly_jobs': 25, 'min_avg_rating': 4.6, 'max_rework_rate_pct': 2.0}
    assert qualifies_for_tier(completed_jobs=30, avg_rating=4.8, rework_rate_pct=1.0, tier=tier) is True
    assert qualifies_for_tier(completed_jobs=30, avg_rating=4.8, rework_rate_pct=4.0, tier=tier) is False


def test_technician_rewards_tier_milestone_badge_and_approval(client, admin_headers, technician_headers):
    r_tier = client.post(
        '/api/technician-rewards/tiers',
        headers=admin_headers,
        json={'tier_code': 'PLATINUM-52', 'title': 'Master Craftsman', 'min_monthly_jobs': 25, 'min_avg_rating': 4.7, 'max_rework_rate_pct': 2.0, 'bonus_inr': 3000.0},
    )
    assert r_tier.status_code == 201

    r_eval = client.post(
        '/api/technician-rewards/evaluate',
        headers=technician_headers,
        json={'technician_id': 4, 'month_tag': '2026-12', 'completed_jobs': 30, 'avg_rating': 4.9, 'rework_rate_pct': 0.0, 'streak_days': 20},
    )
    assert r_eval.status_code == 201
    ev = r_eval.get_json()['data']
    assert ev['payout']['bonus_inr'] == 3000.0
    assert ev['badge']['badge_code'] == 'ZERO_CALLBACK_PRO'

    r_app = client.post(f"/api/technician-rewards/payouts/{ev['payout']['id']}/approve", headers=admin_headers)
    assert r_app.status_code == 200 and r_app.get_json()['data']['status'] == 'APPROVED'
