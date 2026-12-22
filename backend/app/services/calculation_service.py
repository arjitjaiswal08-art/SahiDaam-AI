from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

TWO_DP = Decimal("0.01")
FOUR_DP = Decimal("0.0001")

# Conversion factor to grams for weight & rate normalization
UNIT_TO_GRAMS = {
    "g": Decimal("1"),
    "gm": Decimal("1"),
    "gram": Decimal("1"),
    "grams": Decimal("1"),
    "10g": Decimal("10"),
    "kg": Decimal("1000"),
    "kilogram": Decimal("1000"),
}


def to_decimal(value, default=None) -> Decimal | None:
    if value is None or value == "":
        return default
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return default


def q2(value: Decimal) -> Decimal:
    return value.quantize(TWO_DP, rounding=ROUND_HALF_UP)


def normalize_unit(unit: str | None) -> str:
    if not unit:
        return "g"
    u = unit.strip().lower()
    if u in ("kg", "kilogram", "kgs"):
        return "kg"
    if u in ("10g", "10gm", "10 g", "10 grams"):
        return "10g"
    return "g"


def rate_per_gram(rate: Decimal, rate_unit: str) -> Decimal:
    unit_key = normalize_unit(rate_unit)
    factor = UNIT_TO_GRAMS.get(unit_key, Decimal("1"))
    return rate / factor


def weight_in_grams(weight: Decimal, unit: str) -> Decimal:
    unit_key = normalize_unit(unit)
    factor = UNIT_TO_GRAMS.get(unit_key, Decimal("1"))
    return weight * factor


def calculate_item(item_dict: dict) -> dict:
    """
    Deterministically compute a single bill line item using Python Decimal.
    Returns structured amounts, warnings, and missing fields.
    """
    net_weight = to_decimal(item_dict.get("net_weight"))
    gross_weight = to_decimal(item_dict.get("gross_weight"))
    unit = normalize_unit(item_dict.get("unit"))
    billed_rate = to_decimal(item_dict.get("billed_rate"))
    billed_rate_unit = normalize_unit(item_dict.get("billed_rate_unit") or unit)

    making_charge = q2(to_decimal(item_dict.get("making_charge"), Decimal("0.00")))
    wastage_charge = q2(to_decimal(item_dict.get("wastage_charge"), Decimal("0.00")))
    stone_charge = q2(to_decimal(item_dict.get("stone_charge"), Decimal("0.00")))
    other_charge = q2(to_decimal(item_dict.get("other_charge"), Decimal("0.00")))
    discount = q2(to_decimal(item_dict.get("discount"), Decimal("0.00")))
    tax_amount = q2(to_decimal(item_dict.get("tax_amount"), Decimal("0.00")))
    printed_line_total = to_decimal(item_dict.get("line_total"))

    missing_fields = []
    warnings = []

    effective_weight = net_weight if net_weight is not None else gross_weight
    if net_weight is None and gross_weight is not None:
        warnings.append("Net metal weight missing; using gross weight temporarily. Please verify stone/bead deduction.")
    elif effective_weight is None or effective_weight <= Decimal("0"):
        missing_fields.append("net_weight")

    if billed_rate is None or billed_rate <= Decimal("0"):
        missing_fields.append("billed_rate")

    if gross_weight is not None and net_weight is not None and net_weight > gross_weight:
        warnings.append("Net weight cannot be greater than gross weight. Please check the bill values.")

    if not item_dict.get("purity") and item_dict.get("metal") in ("gold", "silver"):
        warnings.append("Purity (e.g., 22K, 18K, 999, 925) is not specified on this item.")

    if missing_fields:
        return {
            "description": item_dict.get("description") or "Item",
            "metal": item_dict.get("metal") or "other",
            "purity": item_dict.get("purity"),
            "status": "insufficient_data",
            "missing_fields": missing_fields,
            "warnings": warnings,
            "metal_value": None,
            "subtotal_before_tax": None,
            "tax_amount": float(tax_amount),
            "discount": float(discount),
            "making_charge": float(making_charge),
            "wastage_charge": float(wastage_charge),
            "stone_charge": float(stone_charge),
            "other_charge": float(other_charge),
            "calculated_total": None,
            "printed_line_total": float(q2(printed_line_total)) if printed_line_total is not None else None,
            "rate_per_gram": None,
            "net_weight_g": float(weight_in_grams(effective_weight, unit)) if effective_weight is not None else None,
        }

    net_g = weight_in_grams(effective_weight, unit)
    rpg = rate_per_gram(billed_rate, billed_rate_unit)
    metal_value = q2(net_g * rpg)

    extra_charges = making_charge + wastage_charge + stone_charge + other_charge
    taxable_subtotal = q2(metal_value + extra_charges - discount)
    calculated_total = q2(taxable_subtotal + tax_amount)

    # Check if tax looks unusually far from 3% GST for jewellery (advisory only, never hardcoded rule)
    effective_gst_pct = None
    if taxable_subtotal > Decimal("0") and tax_amount > Decimal("0"):
        effective_gst_pct = float(q2((tax_amount / taxable_subtotal) * Decimal("100")))
        if item_dict.get("metal") in ("gold", "silver") and (effective_gst_pct < 2.2 or effective_gst_pct > 3.8):
            warnings.append(
                f"Effective tax rate appears to be {effective_gst_pct:.2f}% (jewellery GST in India is commonly 3% on metal + making; stone/custom charges may differ)."
            )

    making_pct_of_metal = None
    if metal_value > Decimal("0") and (making_charge + wastage_charge) > Decimal("0"):
        making_pct_of_metal = float(q2(((making_charge + wastage_charge) / metal_value) * Decimal("100")))

    return {
        "description": item_dict.get("description") or "Item",
        "metal": item_dict.get("metal") or "other",
        "purity": item_dict.get("purity"),
        "status": "computed",
        "missing_fields": [],
        "warnings": warnings,
        "gross_weight_g": float(weight_in_grams(gross_weight, unit).quantize(FOUR_DP)) if gross_weight is not None else None,
        "net_weight_g": float(net_g.quantize(FOUR_DP)),
        "rate_per_gram": float(q2(rpg)),
        "billed_rate": float(q2(billed_rate)),
        "billed_rate_unit": billed_rate_unit,
        "metal_value": float(metal_value),
        "making_charge": float(making_charge),
        "wastage_charge": float(wastage_charge),
        "stone_charge": float(stone_charge),
        "other_charge": float(other_charge),
        "discount": float(discount),
        "subtotal_before_tax": float(taxable_subtotal),
        "tax_amount": float(tax_amount),
        "effective_gst_pct": effective_gst_pct,
        "making_pct_of_metal": making_pct_of_metal,
        "calculated_total": float(calculated_total),
        "printed_line_total": float(q2(printed_line_total)) if printed_line_total is not None else None,
    }


def verify_bill_arithmetic(
    items: list[dict],
    bill_grand_total,
    bill_tax_total=None,
    bill_discount_total=None,
    rounding_tolerance: str = "1.00",
) -> dict:
    """
    Aggregate deterministic calculations across all bill items and compare
    against the printed grand total. Returns one of the 4 official statuses:
      - verified
      - needs_review
      - calculation_error
      - insufficient_data
    """
    tolerance = Decimal(str(rounding_tolerance))
    item_results = [calculate_item(item) for item in items]

    if not item_results:
        return {
            "arithmetic_status": "insufficient_data",
            "expected_amount": None,
            "billed_amount": float(q2(to_decimal(bill_grand_total))) if to_decimal(bill_grand_total) is not None else None,
            "difference": None,
            "totals": {},
            "items": [],
            "warnings": ["No bill items were found. Please add or confirm at least one item."],
            "missing_fields": ["items"],
        }

    missing_any = []
    warnings = []
    for idx, res in enumerate(item_results):
        for field in res.get("missing_fields", []):
            missing_any.append(f"item[{idx + 1}].{field}")
        warnings.extend(res.get("warnings", []))

    if missing_any:
        printed_total = to_decimal(bill_grand_total)
        return {
            "arithmetic_status": "insufficient_data",
            "expected_amount": None,
            "billed_amount": float(q2(printed_total)) if printed_total is not None else None,
            "difference": None,
            "totals": {},
            "items": item_results,
            "warnings": warnings,
            "missing_fields": missing_any,
        }

    metal_total = sum((Decimal(str(r["metal_value"])) for r in item_results), Decimal("0.00"))
    making_total = sum((Decimal(str(r["making_charge"])) for r in item_results), Decimal("0.00"))
    wastage_total = sum((Decimal(str(r["wastage_charge"])) for r in item_results), Decimal("0.00"))
    stone_total = sum((Decimal(str(r["stone_charge"])) for r in item_results), Decimal("0.00"))
    other_total = sum((Decimal(str(r["other_charge"])) for r in item_results), Decimal("0.00"))
    item_tax_total = sum((Decimal(str(r["tax_amount"])) for r in item_results), Decimal("0.00"))
    item_discount_total = sum((Decimal(str(r["discount"])) for r in item_results), Decimal("0.00"))

    # If bill-level tax/discount was provided and item-level was 0, incorporate bill-level
    header_tax = to_decimal(bill_tax_total, Decimal("0.00"))
    effective_tax = item_tax_total if item_tax_total > Decimal("0") else header_tax

    header_discount = to_decimal(bill_discount_total, Decimal("0.00"))
    effective_discount = item_discount_total if item_discount_total > Decimal("0") else header_discount

    subtotal_before_tax = q2(metal_total + making_total + wastage_total + stone_total + other_total - effective_discount)
    expected_amount = q2(subtotal_before_tax + effective_tax)

    printed_total = to_decimal(bill_grand_total)
    if printed_total is None:
        # Fallback: sum printed line totals if available
        if all(r.get("printed_line_total") is not None for r in item_results):
            printed_total = sum((Decimal(str(r["printed_line_total"])) for r in item_results), Decimal("0.00"))

    if printed_total is None:
        return {
            "arithmetic_status": "insufficient_data",
            "expected_amount": float(expected_amount),
            "billed_amount": None,
            "difference": None,
            "totals": {
                "metal_value": float(q2(metal_total)),
                "making_charge": float(q2(making_total)),
                "wastage_charge": float(q2(wastage_total)),
                "stone_charge": float(q2(stone_total)),
                "other_charge": float(q2(other_total)),
                "discount": float(q2(effective_discount)),
                "subtotal_before_tax": float(subtotal_before_tax),
                "tax_amount": float(q2(effective_tax)),
                "expected_amount": float(expected_amount),
            },
            "items": item_results,
            "warnings": warnings + ["Printed invoice grand total is missing; cannot verify against final bill."],
            "missing_fields": ["grand_total"],
        }

    printed_total = q2(printed_total)
    difference = q2(printed_total - expected_amount)  # positive = printed bill is higher than calculated

    if abs(difference) <= tolerance:
        status = "needs_review" if warnings else "verified"
    else:
        status = "calculation_error"

    return {
        "arithmetic_status": status,
        "expected_amount": float(expected_amount),
        "billed_amount": float(printed_total),
        "difference": float(difference),
        "rounding_tolerance": float(tolerance),
        "totals": {
            "metal_value": float(q2(metal_total)),
            "making_charge": float(q2(making_total)),
            "wastage_charge": float(q2(wastage_total)),
            "stone_charge": float(q2(stone_total)),
            "other_charge": float(q2(other_total)),
            "discount": float(q2(effective_discount)),
            "subtotal_before_tax": float(subtotal_before_tax),
            "tax_amount": float(q2(effective_tax)),
            "expected_amount": float(expected_amount),
            "billed_amount": float(printed_total),
            "difference": float(difference),
        },
        "items": item_results,
        "warnings": warnings,
        "missing_fields": [],
    }
