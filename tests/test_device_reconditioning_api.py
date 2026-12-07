"""
Unit & API integration tests for Device Reconditioning (Domain 56).
"""

from backend.domains.device_reconditioning.validators import evaluate_qc_grade


def test_qc_grade_mapping():
    assert evaluate_qc_grade(True, 90) == ('GRADE_A', 12)
    assert evaluate_qc_grade(True, 70) == ('GRADE_B', 6)
    assert evaluate_qc_grade(False, 95) == ('SCRAP', 0)


def test_device_reconditioning_intake_work_order_qc_and_listing(client, admin_headers, technician_headers):
    r_in = client.post(
        '/api/device-reconditioning/intake',
        headers=technician_headers,
        json={'device_category': 'MICROWAVE', 'brand_model': 'Samsung 28L Convection', 'serial_number': 'SMG-28L-7712', 'acquisition_cost_inr': 2200.0},
    )
    assert r_in.status_code == 201
    uid = r_in.get_json()['data']['id']

    r_wo = client.post(
        f'/api/device-reconditioning/units/{uid}/work-order',
        headers=technician_headers,
        json={'technician_id': 4, 'parts_cost_inr': 600.0, 'labor_cost_inr': 400.0},
    )
    assert r_wo.status_code == 201

    r_qc = client.post(
        f'/api/device-reconditioning/units/{uid}/certify',
        headers=admin_headers,
        json={'electrical_safety_ok': True, 'cosmetic_score': 92, 'target_resale_price_inr': 5000.0},
    )
    assert r_qc.status_code == 201
    res = r_qc.get_json()['data']
    assert res['unit']['stage'] == 'CERTIFIED_RESALE'
    assert res['certificate']['assigned_grade'] == 'GRADE_A'
    # Total cost = 2200 + 600 + 400 = 3200 vs 5000 price -> 36.0% margin
    assert res['listing']['margin_pct'] == 36.0
