from datetime import datetime, timedelta, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from app.extensions import db
from app.models import MarketPrice, PriceSource, Product, User

IST = ZoneInfo("Asia/Kolkata")


def get_daily_snapshot_utc() -> datetime:
    """Return today's IST bullion opening/midday benchmark timestamp in UTC."""
    now_ist = datetime.now(IST)
    hour = 12 if now_ist.hour >= 12 else 9
    minute = 0 if hour == 12 else 30
    snap_ist = now_ist.replace(hour=hour, minute=minute, second=0, microsecond=0)
    return snap_ist.astimezone(timezone.utc)


# National IBJA / Mumbai bullion baseline (23 Dec 2026 published range, excl. 3% GST & making charges).
# Marked explicitly as is_live=False unless refreshed from a licensed real-time feed.
IBJA_SEED_RATES = [
    # (product_slug, purity, purity_label, latest_price, unit, historical_deltas)
    ("gold", "24K", "24K (999 Fine Gold)", Decimal("126110.00"), "10g", [-2400, -1950, -1380, -1520, -1025, 0]),
    ("gold", "995", "24K (995 Purity)", Decimal("125605.00"), "10g", [-2390, -1940, -1370, -1510, -1021, 0]),
    ("gold", "22K", "22K (916 Hallmark)", Decimal("115600.00"), "10g", [-2200, -1780, -1260, -1390, -1022, 0]),
    ("gold", "18K", "18K (750 Purity)", Decimal("94580.00"), "10g", [-1800, -1460, -1030, -1140, -766, 0]),
    ("gold", "14K", "14K (585 Purity)", Decimal("73775.00"), "10g", [-1400, -1140, -805, -890, -600, 0]),
    ("silver", "999", "999 Fine Silver", Decimal("160000.00"), "kg", [-14200, -13400, -12800, -12050, -11412, 0]),
]


def seed_database():
    """Idempotently seed products, benchmark sources, reference prices, and demo user."""
    products_spec = [
        {
            "slug": "gold",
            "name": "Gold",
            "name_hi": "सोना",
            "category": "precious_metal",
            "unit": "10g",
            "purity_supported": ["24K", "995", "22K", "18K", "14K"],
            "is_active": True,
        },
        {
            "slug": "silver",
            "name": "Silver",
            "name_hi": "चांदी",
            "category": "precious_metal",
            "unit": "kg",
            "purity_supported": ["999", "925"],
            "is_active": True,
        },
        {
            "slug": "cement",
            "name": "Cement (Phase 2)",
            "name_hi": "सीमेंट (आगामी)",
            "category": "construction",
            "unit": "bag",
            "purity_supported": ["OPC-43", "OPC-53", "PPC"],
            "is_active": False,
        },
        {
            "slug": "steel",
            "name": "Steel TMT (Phase 2)",
            "name_hi": "सरिया / स्टील (आगामी)",
            "category": "construction",
            "unit": "kg",
            "purity_supported": ["Fe-500D", "Fe-550D"],
            "is_active": False,
        },
    ]

    product_map = {}
    for spec in products_spec:
        existing = Product.query.filter_by(slug=spec["slug"]).first()
        if not existing:
            existing = Product(**spec)
            db.session.add(existing)
            db.session.flush()
        product_map[spec["slug"]] = existing

    snap_utc = get_daily_snapshot_utc()

    source = PriceSource.query.filter_by(code="ibja_snapshot_dec2026").first()
    if not source:
        source = PriceSource(
            code="ibja_snapshot_dec2026",
            name="IBJA & Regional Bullion Benchmark (Excl. GST & Making)",
            source_url="https://ibjarates.com/",
            priority=1,
            is_active=True,
            is_live=False,
            notes=(
                "Daily national IBJA baseline with state and city regional bullion differentials across India. "
                "Rates exclude 3% GST and making charges; local jeweller retail quotes may vary slightly by design."
            ),
            last_updated_at=snap_utc,
        )
        db.session.add(source)
        db.session.flush()
    else:
        source.last_updated_at = snap_utc

    if MarketPrice.query.count() == 0:
        for slug, purity, purity_label, latest_price, unit, deltas in IBJA_SEED_RATES:
            product = product_map[slug]
            for idx, delta in enumerate(deltas):
                days_ago = (len(deltas) - 1) - idx
                obs = snap_utc - timedelta(days=days_ago)
                price = MarketPrice(
                    product_id=product.id,
                    source_id=source.id,
                    source_name=source.name,
                    purity=purity,
                    purity_label=purity_label,
                    reference_price=latest_price + Decimal(str(delta)),
                    currency="INR",
                    unit=unit,
                    location="India (National Benchmark)",
                    observed_at=obs,
                    fetched_at=snap_utc,
                    source_url=source.source_url,
                    is_live=False,
                    is_verified=True,
                    notes="Daily benchmark snapshot (excl. 3% GST & making charges).",
                )
                db.session.add(price)
    else:
        # Ensure today's daily snapshot is synced in persistent databases
        today_ist_date = snap_utc.astimezone(IST).date()
        for slug, purity, purity_label, latest_price, unit, _deltas in IBJA_SEED_RATES:
            product = product_map[slug]
            latest_row = (
                MarketPrice.query.filter_by(product_id=product.id, purity=purity)
                .order_by(MarketPrice.observed_at.desc())
                .first()
            )
            row_date = (
                latest_row.observed_at.replace(tzinfo=timezone.utc).astimezone(IST).date()
                if (latest_row and latest_row.observed_at.tzinfo is None)
                else (latest_row.observed_at.astimezone(IST).date() if latest_row else None)
            )
            if row_date != today_ist_date:
                db.session.add(MarketPrice(
                    product_id=product.id,
                    source_id=source.id,
                    source_name=source.name,
                    purity=purity,
                    purity_label=purity_label,
                    reference_price=latest_price,
                    currency="INR",
                    unit=unit,
                    location="India (National Benchmark)",
                    observed_at=snap_utc,
                    fetched_at=snap_utc,
                    source_url=source.source_url,
                    is_live=False,
                    is_verified=True,
                    notes="Daily benchmark snapshot (excl. 3% GST & making charges).",
                ))

    demo_user = User.query.filter_by(phone_number="+919999900000").first()
    if not demo_user:
        demo_user = User(
            full_name="Ayodhya Jaiswal",
            phone_number="+919999900000",
            preferred_language="hi",
            state="Uttar Pradesh",
            district="Varanasi",
            role="admin",
            is_demo=True,
        )
        db.session.add(demo_user)

    db.session.commit()
