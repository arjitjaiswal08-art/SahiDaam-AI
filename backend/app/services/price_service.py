from decimal import Decimal

from app.extensions import db
from app.models import MarketPrice, PriceSource, Product
from app.services.calculation_service import normalize_unit, q2, rate_per_gram
from app.services.location_rates import (
    INDIA_STATE_CITY_RATES,
    POPULAR_CITIES,
    resolve_location_differential,
)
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


def _apply_regional_diff(product_slug: str, base_price: Decimal, base_unit: str, loc: dict) -> Decimal:
    """Apply regional state/city bullion differential to a base 10g (gold) or kg (silver) price."""
    if product_slug == "gold":
        diff_10g = Decimal(str(loc.get("gold_diff_10g", 0)))
        if diff_10g == 0:
            return base_price
        price_10g = convert_price_unit(base_price, base_unit, "10g") + diff_10g
        return convert_price_unit(price_10g, "10g", base_unit)
    if product_slug == "silver":
        diff_kg = Decimal(str(loc.get("silver_diff_kg", 0)))
        if diff_kg == 0:
            return base_price
        price_kg = convert_price_unit(base_price, base_unit, "kg") + diff_kg
        return convert_price_unit(price_kg, "kg", base_unit)
    return base_price


def get_latest_rates(
    product_slug: str | None = None,
    purity: str | None = None,
    unit: str | None = None,
    state: str | None = None,
    city: str | None = None,
) -> list[dict]:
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
            rate = get_reference_rate(product.slug, p, target_unit=unit, state=state, city=city)
            if rate:
                results.append(rate)
    return results


def get_reference_rate(
    product_slug: str,
    purity: str | None,
    target_unit: str | None = None,
    state: str | None = None,
    city: str | None = None,
) -> dict | None:
    slug = (product_slug or "").lower()
    canon = canonical_purity(slug, purity)
    if not canon:
        return None

    loc = resolve_location_differential(state, city)
    record = _get_latest_record(slug, canon)
    is_purity_adjusted = False
    adjustment_note = None

    # Special rule from PRD Section 9.5:
    # Never silently compare 925 silver with 999 silver!
    if not record and slug == "silver" and canon == "925":
        base_999 = _get_latest_record("silver", "999")
        if base_999:
            regional_999 = _apply_regional_diff("silver", Decimal(base_999.reference_price), base_999.unit, loc)
            adjusted_price = q2(regional_999 * Decimal("0.925"))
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
                "location": loc["label"],
                "state": loc["state"],
                "city": loc["city"],
                "regional_diff": loc["silver_diff_kg"],
                "source_name": base_999.source_name,
                "source_url": base_999.source_url,
                "observed_at": base_999.observed_at.isoformat(),
                "observed_at_ist": format_ist(base_999.observed_at),
                "is_live": base_999.is_live,
                "is_purity_adjusted": True,
                "status": "purity_adjusted_estimate",
                "notes": (
                    "Derived as 92.5% of the regional Silver 999 benchmark (excl. 3% GST & making charges). "
                    "Actual sterling retail rates may vary by local market and hallmarking."
                ),
            }

    if not record:
        return None

    regional_price = _apply_regional_diff(slug, Decimal(record.reference_price), record.unit, loc)
    out_unit = normalize_unit(target_unit or record.unit)
    converted = convert_price_unit(regional_price, record.unit, out_unit)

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
        "location": loc["label"],
        "state": loc["state"],
        "city": loc["city"],
        "regional_diff": loc["gold_diff_10g"] if slug == "gold" else loc["silver_diff_kg"],
        "source_name": record.source_name,
        "source_url": record.source_url,
        "observed_at": record.observed_at.isoformat(),
        "observed_at_ist": format_ist(record.observed_at),
        "is_live": record.is_live,
        "is_purity_adjusted": is_purity_adjusted,
        "status": "available" if record.is_live else "snapshot",
        "notes": adjustment_note or record.notes,
    }


def get_price_history(
    product_slug: str,
    purity: str,
    days: int = 7,
    state: str | None = None,
    city: str | None = None,
) -> list[dict]:
    slug = (product_slug or "gold").lower()
    canon = canonical_purity(slug, purity) or ("22K" if slug == "gold" else "999")
    loc = resolve_location_differential(state, city)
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
        reg = _apply_regional_diff(slug, Decimal(r.reference_price), r.unit, loc)
        price = q2(reg * multiplier)
        out.append({
            "date": r.observed_at.strftime("%d %b"),
            "observed_at": r.observed_at.isoformat(),
            "reference_price": float(price),
            "unit": r.unit,
            "purity": canon,
            "location": loc["label"],
            "is_live": r.is_live,
            "is_purity_adjusted": multiplier != Decimal("1.0"),
        })
    return out


def get_locations_catalogue() -> dict:
    states = []
    total_cities = 0
    for st in INDIA_STATE_CITY_RATES:
        cities = [{"city": c["city"], "city_hi": c["city_hi"]} for c in st["cities"]]
        total_cities += len(cities)
        states.append({
            "state": st["state"],
            "state_hi": st["state_hi"],
            "cities": cities,
        })
    return {
        "states": states,
        "popular_cities": POPULAR_CITIES,
        "state_count": len(states),
        "city_count": total_cities,
    }


def get_all_india_city_directory(query: str | None = None) -> dict:
    g24_rec = _get_latest_record("gold", "24K")
    g22_rec = _get_latest_record("gold", "22K")
    g18_rec = _get_latest_record("gold", "18K")
    s999_rec = _get_latest_record("silver", "999")

    base_24 = Decimal(g24_rec.reference_price) if g24_rec else Decimal("126110.00")
    base_22 = Decimal(g22_rec.reference_price) if g22_rec else Decimal("115600.00")
    base_18 = Decimal(g18_rec.reference_price) if g18_rec else Decimal("94580.00")
    base_s999 = Decimal(s999_rec.reference_price) if s999_rec else Decimal("160000.00")

    q_norm = (query or "").strip().lower()
    directory = []
    for st in INDIA_STATE_CITY_RATES:
        if st["state"] == "All India (National)":
            continue
        for c in st["cities"]:
            if q_norm:
                hay = f"{st['state']} {st['state_hi']} {c['city']} {c['city_hi']}".lower()
                if q_norm not in hay:
                    continue
            gd = Decimal(str(c["gold_diff_10g"]))
            sd = Decimal(str(c["silver_diff_kg"]))
            s999_val = q2(base_s999 + sd)
            directory.append({
                "state": st["state"],
                "state_hi": st["state_hi"],
                "city": c["city"],
                "city_hi": c["city_hi"],
                "gold_24k_10g": float(q2(base_24 + gd)),
                "gold_22k_10g": float(q2(base_22 + gd)),
                "gold_18k_10g": float(q2(base_18 + gd)),
                "silver_999_kg": float(s999_val),
                "silver_925_kg": float(q2(s999_val * Decimal("0.925"))),
                "gold_diff_10g": c["gold_diff_10g"],
                "silver_diff_kg": c["silver_diff_kg"],
            })

    return {
        "observed_at": g22_rec.observed_at.isoformat() if g22_rec else None,
        "observed_at_ist": format_ist(g22_rec.observed_at) if g22_rec else None,
        "source_name": g22_rec.source_name if g22_rec else "IBJA & Regional Bullion Benchmark",
        "count": len(directory),
        "directory": directory,
    }


def compare_rate_with_benchmark(
    product_slug: str,
    purity: str | None,
    billed_rate,
    billed_rate_unit: str = "g",
    review_threshold_pct: str = "5.0",
    state: str | None = None,
    city: str | None = None,
) -> dict:
    """
    Compare a billed per-unit metal rate against a matched purity, unit & regional reference rate.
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
    ref = get_reference_rate(product_slug, purity, target_unit=unit, state=state, city=city)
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
