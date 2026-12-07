"""
Unit & API integration tests for B2B Contract SLAs (Domain 66).
"""

from backend.domains.b2b_contract_slas.validators import compute_sla_scorecard_and_credit


def test_b2b_sla_breach_penalty_math():
    met = compute_sla_scorecard_and_credit(
        total_tickets=100, breached_tickets=1, uptime_target_pct=98.0, monthly_retainer_inr=100000.0, penalty_pct_per_point=2.0
    )
    assert met['sla_status'] == 'MET' and met['credit_amount_inr'] == 0.0

    # 95% vs 98% target = 3 points shortfall * 2% = 6% of 100,000 = 6,000 INR credit
    breach = compute_sla_scorecard_and_credit(
        total_tickets=100, breached_tickets=5, uptime_target_pct=98.0, monthly_retainer_inr=100000.0, penalty_pct_per_point=2.0
    )
    assert breach['sla_status'] == 'BREACHED' and breach['credit_amount_inr'] == 6000.0


def test_b2b_sla_policy_breach_and_monthly_credit_note_api(client, admin_headers, technician_headers):
    r_pol = client.post(
        '/api/b2b-slas/policies',
        headers=admin_headers,
        json={'policy_code': 'BCS-TECHPARK-66', 'account_name': 'EcoSpace IT Park', 'monthly_retainer_inr': 80000.0, 'uptime_target_pct': 98.0, 'penalty_pct_per_point': 2.5},
    )
    assert r_pol.status_code == 201
    pid = r_pol.get_json()['data']['id']

    r_b = client.post(f'/api/b2b-slas/policies/{pid}/breaches', headers=technician_headers, json={'booking_id': 312, 'delay_minutes': 45, 'root_cause': 'Chiller PCB delayed'})
    assert r_b.status_code == 201

    r_eval = client.post(f'/api/b2b-slas/policies/{pid}/evaluate', headers=admin_headers, json={'month_tag': '2026-12', 'total_tickets': 100, 'breached_tickets': 4})
    assert r_eval.status_code == 201
    res = r_eval.get_json()['data']
    assert res['scorecard']['sla_status'] == 'BREACHED'
    # 96% vs 98% = 2 pts * 2.5% = 5% of 80,000 = 4,000 INR
    assert res['credit_note']['credit_amount_inr'] == 4000.0
