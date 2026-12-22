from decimal import Decimal

from app.services.calculation_service import verify_bill_arithmetic
from app.services.price_service import convert_price_unit


def test_silver_anklet_verified_arithmetic():
    items = [
        {
            "description": "Silver Anklet",
            "metal": "silver",
            "purity": "925",
            "gross_weight": 250,
            "net_weight": 240,
            "unit": "g",
            "billed_rate": 140,
            "billed_rate_unit": "g",
            "making_charge": 500,
            "tax_amount": 1023,
            "line_total": 35123,
        }
    ]
    res = verify_bill_arithmetic(items, bill_grand_total=35123)
    assert res["arithmetic_status"] == "verified"
    assert res["totals"]["metal_value"] == 33600.0
    assert res["expected_amount"] == 35123.0
    assert res["difference"] == 0.0


def test_gold_18k_calculation_error():
    items = [
        {
            "description": "18K Ring",
            "metal": "gold",
            "purity": "18K",
            "net_weight": 5.2,
            "unit": "g",
            "billed_rate": 95000,
            "billed_rate_unit": "10g",
            "making_charge": 3500,
            "tax_amount": 1587,
        }
    ]
    res = verify_bill_arithmetic(items, bill_grand_total=56987)
    assert res["arithmetic_status"] == "calculation_error"
    assert res["totals"]["metal_value"] == 49400.0
    assert res["expected_amount"] == 54487.0
    assert res["difference"] == 2500.0


def test_missing_rate_returns_insufficient_data():
    items = [
        {
            "description": "Gold Ornament",
            "metal": "gold",
            "purity": None,
            "net_weight": 10,
            "unit": "g",
            "billed_rate": None,
        }
    ]
    res = verify_bill_arithmetic(items, bill_grand_total=120000)
    assert res["arithmetic_status"] == "insufficient_data"
    assert "item[1].billed_rate" in res["missing_fields"]


def test_discount_and_rounding_tolerance():
    items = [
        {
            "description": "22K Necklace",
            "metal": "gold",
            "purity": "22K",
            "net_weight": 12.5,
            "unit": "g",
            "billed_rate": 122000,
            "billed_rate_unit": "10g",
            "making_charge": 8250,
            "wastage_charge": 1500,
            "discount": 1000,
            "tax_amount": 4837.50,
        }
    ]
    # 152500 + 8250 + 1500 - 1000 = 161250; + 4837.50 = 166087.50 -> rounded ₹166,088
    res = verify_bill_arithmetic(items, bill_grand_total=166088)
    assert res["arithmetic_status"] == "verified"
    assert abs(res["difference"]) == 0.5


def test_unit_conversion_decimal_precision():
    assert convert_price_unit(Decimal("125085.00"), "10g", "g") == Decimal("12508.50")
    assert convert_price_unit(Decimal("148588.00"), "kg", "g") == Decimal("148.59")
    assert convert_price_unit(Decimal("148.59"), "g", "kg") == Decimal("148590.00")
