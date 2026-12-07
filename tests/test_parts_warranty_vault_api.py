"""
API integration tests for Domain 34 (/api/parts-vault).
"""


def test_oem_seal_recall_and_refrigerant_tracking_e2e(client, admin_headers, technician_headers):
    # Admin registers OEM seal
    r_seal = client.post(
        '/api/parts-vault/seals',
        headers=admin_headers,
        json={
            'part_sku': 'VALVE-SOL-220',
            'manufacturer': 'Samsung OEM',
            'batch_code': 'B26-NOV',
            'serial_number': 'SN-SOL-77881',
            'oem_warranty_months': 12,
        },
    )
    assert r_seal.status_code == 201
    seal = r_seal.get_json()['data']

    # Technician verifies authentic seal
    r_ver = client.post(
        '/api/parts-vault/seals/verify',
        headers=technician_headers,
        json={'serial_number': 'SN-SOL-77881', 'hmac_signature': seal['hmac_signature']},
    )
    assert r_ver.status_code == 200
    assert r_ver.get_json()['data']['verified'] is True

    # Recall flags matching seal -> submit recall recovery claim
    r_rec = client.post(
        '/api/parts-vault/recalls',
        headers=admin_headers,
        json={
            'manufacturer': 'Samsung OEM',
            'part_sku': 'VALVE-SOL-220',
            'batch_code': 'B26-NOV',
            'defect_reason': 'Solenoid insulation cracking in humid zones',
            'safety_severity': 'HIGH',
        },
    )
    assert r_rec.status_code == 201
    camp = r_rec.get_json()['data']
    assert camp['affected_units_flagged'] >= 1

    r_clm = client.post(
        f"/api/parts-vault/recalls/{camp['id']}/claims",
        headers=admin_headers,
        json={'seal_id': seal['id'], 'replacement_cost_inr': 1200.0, 'labor_allowance_inr': 350.0},
    )
    assert r_clm.status_code == 201
    assert r_clm.get_json()['data']['total_recovery_inr'] == 1550.0

    # Technician logs compliant R32 refrigerant handling
    r_ref = client.post(
        '/api/parts-vault/refrigerant-logs',
        headers=technician_headers,
        json={
            'booking_id': 'BK-HVAC-10',
            'cylinder_serial': 'CYL-R32-11',
            'refrigerant_type': 'R32',
            'weight_issued_grams': 800.0,
            'weight_charged_grams': 650.0,
            'weight_recovered_grams': 130.0,
        },
    )
    assert r_ref.status_code == 201
    assert r_ref.get_json()['data']['compliance_status'] == 'COMPLIANT'
