import pytest

from app import create_app
from app.config import TestConfig


@pytest.fixture()
def client():
    app = create_app(TestConfig)
    with app.test_client() as client:
        yield client


def _auth(client):
    resp = client.post("/api/v1/auth/demo")
    token = resp.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_create_retail_receipt_and_pdf_with_qr(client):
    headers = _auth(client)
    resp = client.post(
        "/api/v1/invoices",
        json={
            "mode": "merchant",
            "is_gst_invoice": False,
            "shop_name": "Shree Ganesh Jewellers",
            "shop_phone": "9876543210",
            "shop_address": "Chowk, Varanasi, UP",
            "customer_name": "Sunita Devi",
            "customer_phone": "9123456789",
            "apply_gst": True,
            "gst_rate_pct": 3,
            "payment_status": "paid",
            "payment_method": "upi",
            "items": [
                {
                    "category": "silver",
                    "product_name": "Silver Payal",
                    "purity": "925",
                    "weight_g": 240,
                    "rate_per_g": 140,
                    "making_charge": 500,
                    "other_charge": 0,
                }
            ],
        },
        headers=headers,
    )
    assert resp.status_code == 201
    data = resp.get_json()
    inv = data["invoice"]
    share = data["share"]

    # Deterministic math: 240 * 140 = 33600 + 500 = 34100; 3% GST = 1023; total = 35123
    assert inv["document_label"] == "retail_receipt"
    assert inv["metal_value_total"] == 33600.0
    assert inv["making_total"] == 500.0
    assert inv["tax_total"] == 1023.0
    assert inv["grand_total"] == 35123.0
    assert "whatsapp_message" in share
    assert "sms_message" in share

    # PDF generation check
    pdf_resp = client.get(f"/api/v1/invoices/{inv['id']}/pdf", headers=headers)
    assert pdf_resp.status_code == 200
    assert pdf_resp.mimetype == "application/pdf"
    assert pdf_resp.data[:4] == b"%PDF"

    # Public QR verification check
    token = share["share_token"]
    pub = client.get(f"/api/v1/invoices/public/{token}")
    assert pub.status_code == 200
    assert pub.get_json()["verified"] is True
    assert pub.get_json()["invoice"]["grand_total"] == 35123.0

    # Public PDF download check
    pub_pdf = client.get(f"/api/v1/invoices/public/{token}/pdf")
    assert pub_pdf.status_code == 200
    assert pub_pdf.data[:4] == b"%PDF"


def test_gst_tax_invoice_requires_seller_gstin(client):
    headers = _auth(client)
    bad = client.post(
        "/api/v1/invoices",
        json={
            "is_gst_invoice": True,
            "shop_name": "No GSTIN Shop",
            "customer_name": "Test Buyer",
            "items": [{"category": "gold", "product_name": "Ring", "purity": "22K", "weight_g": 5, "rate_per_g": 11450}],
        },
        headers=headers,
    )
    assert bad.status_code == 400
    assert bad.get_json()["error"]["code"] == "GSTIN_REQUIRED"

    ok = client.post(
        "/api/v1/invoices",
        json={
            "is_gst_invoice": True,
            "seller_gstin": "09ABCDE1234F1Z5",
            "shop_name": "Lakshmi Jewellers",
            "customer_name": "Test Buyer",
            "apply_gst": True,
            "gst_rate_pct": 3,
            "items": [{"category": "gold", "product_name": "Ring", "purity": "22K", "weight_g": 5, "rate_per_g": 11450}],
        },
        headers=headers,
    )
    assert ok.status_code == 201
    assert ok.get_json()["invoice"]["document_label"] == "gst_tax_invoice"
    assert ok.get_json()["invoice"]["is_gst_invoice"] is True


def test_stateless_share_token_survives_serverless_cold_start():
    """
    Create an invoice in container A, then instantiate a brand-new isolated
    in-memory DB app (container B) and verify public verify, PDF, and QR all succeed,
    while any tampered token is rejected.
    """
    app_a = create_app(TestConfig)
    with app_a.test_client() as client_a:
        headers = _auth(client_a)
        res = client_a.post(
            "/api/v1/invoices",
            json={
                "shop_name": "Kashi Bullion House",
                "customer_name": "Ayodhya Jaiswal",
                "customer_phone": "9876543210",
                "apply_gst": True,
                "gst_rate_pct": 3,
                "items": [
                    {
                        "category": "gold",
                        "product_name": "22K Gold Chain",
                        "purity": "22K",
                        "weight_g": 10,
                        "rate_per_g": 11458,
                        "making_charge": 2500,
                    }
                ],
            },
            headers=headers,
        )
        assert res.status_code == 201
        token = res.get_json()["share"]["share_token"]
        assert token.startswith("s2.")
        assert len(token) < 260

    # Brand-new serverless instance with empty DB
    app_b = create_app(TestConfig)
    with app_b.test_client() as client_b:
        pub = client_b.get(f"/api/v1/invoices/public/{token}")
        assert pub.status_code == 200
        body = pub.get_json()
        assert body["verified"] is True
        assert body["invoice"]["shop_name"] == "Kashi Bullion House"
        assert body["invoice"]["customer_name"] == "Ayodhya Jaiswal"

        pdf = client_b.get(f"/api/v1/invoices/public/{token}/pdf")
        assert pdf.status_code == 200
        assert pdf.data[:4] == b"%PDF"

        qr = client_b.get(f"/api/v1/invoices/public/{token}/qr")
        assert qr.status_code == 200
        assert qr.mimetype == "image/png"

        # Tampered token must fail signature check
        tampered = token[:-2] + ("AA" if not token.endswith("AA") else "BB")
        bad = client_b.get(f"/api/v1/invoices/public/{tampered}")
        assert bad.status_code == 404
