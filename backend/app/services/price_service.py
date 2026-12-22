from decimal import Decimal

from app.extensions import db
from app.models import MarketPrice, PriceSource, Product
from app.services.calculation_service import normalize_unit, q2, rate_per_gram
from app.utils.formatting import format_ist

# Purity alias mapping for clean matching
PURITY_ALIASES = {
    "gold": {
        "24k": "24K",
        "24kt": "24K",
        "999": "24K",
        "99.9": "24K",
        "995": "995",
        "99.5": "995",
        "22k": "22K",
        "22kt": "22K",
        "916": "22K",
        "91.6": "22K",
        "18k": "18K",
        "18kt": "18K",
        "750": "18K",
        "75": "18K",
        "14k": "14K",
        "14kt": "14K",
        "585": "14K",
    },
    "silver": {
        "999": "999",
        "99.9": "999",
        "fine": "999",
        "925": "925",
        "92.5": "925",
        "sterling": "925",
    },
}


def canonical_purity(product_slug: str, raw_purity: str | None) -> str | None:
    if not raw_purity:
        return None
    key = raw_purity.strip().lower().replace(" ", "")
    return PURITY_ALIASES.get(product_slug.lower(), {}).get(key, raw_purity.strip().upper())


def convert_price_unit(price: Decimal, from_unit: str, to_unit: str) -> Decimal:
    per_g = rate_per_gram(price, from_unit)
    norm_to = normalize_unit(to_unit)
    if norm_to == "10g":
        return q2(per_g * Decimal("10"))
    if norm_to == "kg":
        return q2(per_g * Decimal("1000"))
    return q2(per_g)


def _get_latest_record(product_slug: str, purity: str) -> MarketPrice | None:
    product = Product.query.filter_by(slug=product_slug.lower()).first()
    if not product:
        return None
    return (
        db.session.query(MarketPrice)
        .join(PriceSource, MarketPrice.source_id == PriceSource.id)
        .filter(
            MarketPrice.product_id == product.id,
            MarketPrice.purity == purity,
            PriceSource.is_active.is_(True),
        )
        .order_by(MarketPrice.observed_at.desc(), PriceSource.priority.asc())
        .first()
    )


def get_latest_rates(product_slug: str | None = None, purity: str | None = None, unit: str | None = None) -> list[dict]:
    products = (
        Product.query.filter_by(slug=product_slug.lower()).all()
        if product_slug
        else Product.query.filter_by(is_active=True).order_by(Product.slug.asc()).all()
    )
    results = []
    for product in products:
        purities = (
            [canonical_purity(product.slug, purity)]
            if purity
            else product.purity_supported or []
        )
        for p in purities:
            if not p:
                continue
            rate = get_reference_rate(product.slug, p, target_unit=unit)
            if rate:
                results.append(rate)
    return results


def get_reference_rate(product_slug: str, purity: str | None, target_unit: str | None = None) -> dict | None:
    slug = (product_slug or "").lower()
    canon = canonical_purity(slug, purity)
    if not canon:
        return None

    record = _get_latest_record(slug, canon)
    is_purity_adjusted = False
    adjustment_note = None

    # Special rule from PRD Section 9.5:
    # Never silently compare 925 silver with 999 silver!
    # Derive an explicitly labeled 92.5% purity-adjusted benchmark if 925 feed is not directly stored.
    if not record and slug == "silver" and canon == "925":
        base_999 = _get_latest_record("silver", "999")
        if base_999:
            adjusted_price = q2(Decimal(base_999.reference_price) * Decimal("0.925"))
            out_unit = normalize_unit(target_unit or base_999.unit)
            converted = convert_price_unit(adjusted_price, base_999.unit, out_unit)
            return {
                "product": "silver",
                "product_name": "Silver",
                "product_name_hi": "चांदी",
                "purity": "925",
                "purity_label": "925 Sterling Silver (Purity-adjusted from 999)",
                "reference_price": float(converted),
                "reference_price_per_g": float(q2(rate_per_gram(converted, out_unit))),
                "currency": "INR",
                "unit": out_unit,
                "location": base_999.location,
                "source_name": base_999.source_name,
                "source_url": base_999.source_url,
                "observed_at": base_999.observed_at.isoformat(),
                "observed_at_ist": format_ist(base_999.observed_at),
                "is_live": base_999.is_live,
                "is_purity_adjusted": True,
                "status": "purity_adjusted_estimate",
                "notes": (
                    "Derived as 92.5% of the Silver 999 benchmark (excl. 3% GST & making charges). "
                    "Actual sterling retail rates may vary by local market and hallmarking."
                ),
            }

    if not record:
        return None

    out_unit = normalize_unit(target_unit or record.unit)
    converted = convert_price_unit(Decimal(record.reference_price), record.unit, out_unit)

    return {
        "product": slug,
        "product_name": record.product.name if record.product else slug.title(),
        "product_name_hi": record.product.name_hi if record.product else slug.title(),
        "purity": record.purity,
        "purity_label": record.purity_label or record.purity,
        "reference_price": float(converted),
        "reference_price_per_g": float(q2(rate_per_gram(converted, out_unit))),
        "currency": record.currency,
        "unit": out_unit,
        "location": record.location,
        "source_name": record.source_name,
        "source_url": record.source_url,
        "observed_at": record.observed_at.isoformat(),
        "observed_at_ist": format_ist(record.observed_at),
        "is_live": record.is_live,
        "is_purity_adjusted": is_purity_adjusted,
        "status": "available" if record.is_live else "snapshot",
        "notes": adjustment_note or record.notes,
    }


def get_price_history(product_slug: str, purity: str, days: int = 7) -> list[dict]:
    slug = (product_slug or "gold").lower()
    canon = canonical_purity(slug, purity) or ("22K" if slug == "gold" else "999")
    multiplier = Decimal("1.0")
    lookup_purity = canon
    if slug == "silver" and canon == "925":
        lookup_purity = "999"
        multiplier = Decimal("0.925")

    product = Product.query.filter_by(slug=slug).first()
    if not product:
        return []

    rows = (
        db.session.query(MarketPrice)
        .filter(MarketPrice.product_id == product.id, MarketPrice.purity == lookup_purity)
        .order_by(MarketPrice.observed_at.asc())
        .all()
    )
    if days > 0:
        rows = rows[-days:]

    out = []
    for r in rows:
        price = q2(Decimal(r.reference_price) * multiplier)
        out.append({
            "date": r.observed_at.strftime("%d %b"),
            "observed_at": r.observed_at.isoformat(),
            "reference_price": float(price),
            "unit": r.unit,
            "purity": canon,
            "is_live": r.is_live,
            "is_purity_adjusted": multiplier != Decimal("1.0"),
        })
    return out


def compare_rate_with_benchmark(
    product_slug: str,
    purity: str | None,
    billed_rate,
    billed_rate_unit: str = "g",
    review_threshold_pct: str = "5.0",
) -> dict:
    """
    Compare a billed per-unit metal rate against a matched purity & unit reference rate.
    Never labels a shopkeeper dishonest — explains percentage difference calmly.
    """
    if product_slug not in ("gold", "silver"):
        return {
            "product": product_slug,
            "purity": purity,
            "price_status": "insufficient_data",
            "reason": "Market benchmark integration for this category is scheduled for Phase 2.",
            "reference": None,
        }

    if not purity or billed_rate is None:
        return {
            "product": product_slug,
            "purity": purity,
            "price_status": "insufficient_data",
            "reason": "Purity or billed rate is missing, so a fair purity-matched benchmark cannot be selected.",
            "reference": None,
        }

    unit = normalize_unit(billed_rate_unit)
    ref = get_reference_rate(product_slug, purity, target_unit=unit)
    if not ref:
        return {
            "product": product_slug,
            "purity": purity,
            "price_status": "insufficient_data",
            "reason": f"No active benchmark rate found for {product_slug} ({purity}).",
            "reference": None,
        }

    billed_dec = Decimal(str(billed_rate))
    billed_per_g = q2(rate_per_gram(billed_dec, unit))
    ref_per_g = Decimal(str(ref["reference_price_per_g"]))
    diff_per_g = q2(billed_per_g - ref_per_g)
    diff_pct = q2((diff_per_g / ref_per_g) * Decimal("100")) if ref_per_g > 0 else Decimal("0.00")

    threshold = Decimal(str(review_threshold_pct))
    if abs(diff_pct) <= threshold:
        status = "needs_review" if ref.get("is_purity_adjusted") else "verified"
    else:
        status = "needs_review"

    return {
        "product": product_slug,
        "purity": ref["purity"],
        "purity_label": ref["purity_label"],
        "price_status": status,
        "billed_rate": float(q2(billed_dec)),
        "billed_rate_unit": unit,
        "billed_rate_per_g": float(billed_per_g),
        "reference_rate": ref["reference_price"],
        "reference_unit": ref["unit"],
        "reference_rate_per_g": float(ref_per_g),
        "difference_per_g": float(diff_per_g),
        "difference_pct": float(diff_pct),
        "threshold_pct": float(threshold),
        "is_purity_adjusted": ref["is_purity_adjusted"],
        "is_live": ref["is_live"],
        "source_name": ref["source_name"],
        "source_url": ref["source_url"],
        "observed_at": ref["observed_at"],
        "observed_at_ist": ref["observed_at_ist"],
        "location": ref["location"],
        "notes": ref["notes"],
    }
