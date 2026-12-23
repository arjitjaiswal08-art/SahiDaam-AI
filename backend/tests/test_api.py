import io

import pytest

from app import create_app
from app.config import TestConfig


@pytest.fixture()
def client():
    app = create_app(TestConfig)
    with app.test_client() as client:
        yield client


def _get_auth_headers(client):
    resp = client.post("/api/v1/auth/demo")
    assert resp.status_code == 200
    token = resp.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_endpoint(client):
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["success"] is True
    assert data["database"] == "connected"


def test_otp_auth_flow(client):
    s = client.post("/api/v1/auth/send-otp", json={"phone_number": "9876543210"})
    assert s.status_code == 200
    dev_otp = s.get_json()["dev_otp"]

    bad = client.post("/api/v1/auth/verify-otp", json={"phone_number": "9876543210", "otp": "000000"})
    assert bad.status_code == 400

    ok = client.post(
        "/api/v1/auth/verify-otp",
        json={"phone_number": "9876543210", "otp": dev_otp, "full_name": "Sunita Devi", "preferred_language": "hi"},
    )
    assert ok.status_code == 200
    assert ok.get_json()["user"]["full_name"] == "Sunita Devi"


def test_prices_and_purity_adjusted_silver_925(client):
    latest = client.get("/api/v1/prices/latest?product=gold&purity=22K&unit=10g")
    assert latest.status_code == 200
    rate = latest.get_json()["rate"]
    assert rate["reference_price"] == 115600.0
    assert rate["is_live"] is False  # Never falsely claim snapshot is live

    # Regional city differential: Delhi (+150/10g over Mumbai/National IBJA baseline)
    delhi = client.get("/api/v1/prices/latest?product=gold&purity=22K&unit=10g&state=Delhi&city=New+Delhi")
    assert delhi.status_code == 200
    d_rate = delhi.get_json()["rate"]
    assert d_rate["reference_price"] == 115750.0
    assert d_rate["location"] == "New Delhi, Delhi"

    # All-India locations catalogue & directory search
    loc_resp = client.get("/api/v1/prices/locations")
    assert loc_resp.status_code == 200
    assert loc_resp.get_json()["state_count"] >= 36
    assert loc_resp.get_json()["city_count"] >= 100

    ayodhya_dir = client.get("/api/v1/prices/directory?q=Ayodhya")
    assert ayodhya_dir.status_code == 200
    rows = ayodhya_dir.get_json()["directory"]
    assert len(rows) == 1
    assert rows[0]["city"] == "Ayodhya"
    assert rows[0]["state"] == "Uttar Pradesh"

    silver925 = client.get("/api/v1/prices/latest?product=silver&purity=925&unit=g")
    assert silver925.status_code == 200
    s_rate = silver925.get_json()["rate"]
    assert s_rate["is_purity_adjusted"] is True
    assert s_rate["status"] == "purity_adjusted_estimate"


def test_full_sample_bill_journey_and_hindi_ai_qa(client):
    headers = _get_auth_headers(client)

    # Create sample silver anklet bill
    created = client.post(
        "/api/v1/bills/sample",
        json={"sample_id": "silver_anklet_verified", "auto_analyze": False},
        headers=headers,
    )
    assert created.status_code == 201
    bill_id = created.get_json()["bill"]["id"]

    # Analyze in Hindi
    analyzed = client.post(
        f"/api/v1/bills/{bill_id}/analyze",
        json={"language": "hi"},
        headers=headers,
    )
    assert analyzed.status_code == 200
    analysis = analyzed.get_json()["analysis"]
    assert analysis["arithmetic_status"] == "verified"
    assert "₹500" in analysis["explanation"]
    assert "₹35,123" in analysis["explanation"]

    # Ask grounded voice/text question in Hindi
    chat_resp = client.post(
        "/api/v1/ai/chat",
        json={"bill_id": bill_id, "message": "भैया इसमें मेकिंग चार्ज कितना है?", "language": "hi"},
        headers=headers,
    )
    assert chat_resp.status_code == 200
    assert "₹500" in chat_resp.get_json()["assistant_message"]["content"]

    # Delete bill permanently
    deleted = client.delete(f"/api/v1/bills/{bill_id}", headers=headers)
    assert deleted.status_code == 200
    assert client.get(f"/api/v1/bills/{bill_id}", headers=headers).status_code == 404


def test_upload_bill_and_calc_error_detection(client):
    headers = _get_auth_headers(client)
    fake_img = (io.BytesIO(b"\x89PNG\r\n\x1a\nfake"), "bill_photo.png")
    up = client.post(
        "/api/v1/bills/upload",
        data={"file": fake_img},
        content_type="multipart/form-data",
        headers=headers,
    )
    assert up.status_code == 201
    bill_id = up.get_json()["bill"]["id"]
    assert up.get_json()["bill"]["extraction_mode"] == "manual_review_required"

    # Update extracted values with an intentional mismatch
    patch = client.patch(
        f"/api/v1/bills/{bill_id}/items",
        json={
            "shop_name": "Test Jewellers",
            "grand_total": 60000,
            "items": [
                {
                    "description": "18K Ring",
                    "metal": "gold",
                    "purity": "18K",
                    "net_weight": 5.0,
                    "unit": "g",
                    "billed_rate": 94000,
                    "billed_rate_unit": "10g",
                    "making_charge": 2000,
                    "tax_amount": 1470,
                }
            ],
        },
        headers=headers,
    )
    assert patch.status_code == 200

    res = client.post(f"/api/v1/bills/{bill_id}/analyze", json={"language": "en"}, headers=headers)
    assert res.status_code == 200
    assert res.get_json()["analysis"]["arithmetic_status"] == "calculation_error"
    assert res.get_json()["analysis"]["expected_amount"] == 50470.0
    assert res.get_json()["analysis"]["difference"] == 9530.0


def test_ownership_protection(client):
    demo_headers = _get_auth_headers(client)
    created = client.post("/api/v1/bills/sample", json={"sample_id": "silver_anklet_verified"}, headers=demo_headers)
    bill_id = created.get_json()["bill"]["id"]

    # Another user must not be able to read demo user's bill
    s = client.post("/api/v1/auth/send-otp", json={"phone_number": "9123456789"})
    otp = s.get_json()["dev_otp"]
    v = client.post("/api/v1/auth/verify-otp", json={"phone_number": "9123456789", "otp": otp})
    other_headers = {"Authorization": f"Bearer {v.get_json()['access_token']}"}

    assert client.get(f"/api/v1/bills/{bill_id}", headers=other_headers).status_code == 404
    assert client.delete(f"/api/v1/bills/{bill_id}", headers=other_headers).status_code == 404


def test_general_ai_qa_without_bill(client):
    headers = _get_auth_headers(client)
    resp = client.post(
        "/api/v1/ai/chat",
        json={"message": "आज सोने 22K और 24K का क्या भाव है?", "language": "hi"},
        headers=headers,
    )
    assert resp.status_code == 200
    reply = resp.get_json()["assistant_message"]["content"]
    assert "22K" in reply
    assert "IBJA" in reply
