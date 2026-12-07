"""
Tests for Knowledge Base CMS REST API (/api/kb-cms).
"""


def test_knowledge_base_cms_articles_codes_and_votes(client, admin_headers, customer_headers):
    art_resp = client.post(
        "/api/kb-cms/articles",
        headers=admin_headers,
        json={
            "title": "AC Drain Line Safe Check",
            "appliance_type": "AC",
            "summary_text": "Turn off mains MCB before inspecting drain pipe.",
            "safety_warning": "Disconnect power supply first.",
            "hi_title": "एसी ड्रेन पाइप सुरक्षा जांच",
        },
    )
    assert art_resp.status_code == 201
    article = art_resp.get_json()["data"]["article"]

    code_resp = client.post(
        "/api/kb-cms/error-codes",
        headers=admin_headers,
        json={
            "brand_name": "LG",
            "appliance_type": "AC",
            "error_code": "CH38",
            "diagnosis_hint": "Low refrigerant charge detected.",
            "requires_technician": True,
            "article_id": article["id"],
        },
    )
    assert code_resp.status_code == 201

    lookup_resp = client.get("/api/kb-cms/lookup?brand_name=LG&error_code=CH38", headers=customer_headers)
    assert lookup_resp.status_code == 200
    assert len(lookup_resp.get_json()["data"]) == 1

    vote_resp = client.post(
        f"/api/kb-cms/articles/{article['id']}/vote",
        headers=customer_headers,
        json={"is_helpful": True, "comment": "Clear safety steps"},
    )
    assert vote_resp.status_code == 201
    assert vote_resp.get_json()["data"]["article"]["helpful_votes"] == 1
