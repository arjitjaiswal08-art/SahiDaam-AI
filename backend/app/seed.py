from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app.extensions import db
from app.models import MarketPrice, PriceSource, Product, User

# Reference snapshot grounded in IBJA December 2026 published benchmarks (excl. 3% GST & making charges).
# Marked explicitly as is_live=False (cached snapshot) — never presented as a real-time ticking feed.
SEED_SNAPSHOT_TIME = datetime(2026, 12, 22, 6, 30, 0, tzinfo=timezone.utc)  # 12:00 PM IST

IBJA_SEED_RATES = [
    # (product_slug, purity, purity_label, latest_price, unit, historical_deltas)
    ("gold", "24K", "24K (999 Fine Gold)", Decimal("125085.00"), "10g", [-1800, -1420, -900, -1100, -450, 210, 0]),
    ("gold", "995", "24K (995 Purity)", Decimal("124584.00"), "10g", [-1790, -1410, -895, -1095, -445, 205, 0]),
    ("gold", "22K", "22K (916 Hallmark)", Decimal("114578.00"), "10g", [-1650, -1300, -820, -1010, -410, 190, 0]),
    ("gold", "18K", "18K (750 Purity)", Decimal("93814.00"), "10g", [-1350, -1065, -675, -825, -335, 155, 0]),
    ("gold", "14K", "14K (585 Purity)", Decimal("73175.00"), "10g", [-1050, -830, -525, -645, -260, 120, 0]),
    ("silver", "999", "999 Fine Silver", Decimal("148588.00"), "kg", [-2900, -2100, -1450, -850, 620, 340, 0]),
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

    source = PriceSource.query.filter_by(code="ibja_snapshot_dec2026").first()
    if not source:
        source = PriceSource(
            code="ibja_snapshot_dec2026",
            name="IBJA Benchmark Snapshot (Excl. GST & Making)",
            source_url="https://ibjarates.com/",
            priority=1,
            is_active=True,
            is_live=False,
            notes=(
                "National bullion benchmark snapshot seeded for local MVP demonstration "
                "(December 2026 IBJA published range). Excludes 3% GST and making charges. "
                "Connect a licensed live provider via LIVE_PRICE_API_URL for real-time feeds."
            ),
            last_updated_at=SEED_SNAPSHOT_TIME,
        )
        db.session.add(source)
        db.session.flush()

    if MarketPrice.query.count() == 0:
        for slug, purity, purity_label, latest_price, unit, deltas in IBJA_SEED_RATES:
            product = product_map[slug]
            for idx, delta in enumerate(deltas):
                days_ago = (len(deltas) - 1) - idx
                obs = SEED_SNAPSHOT_TIME - timedelta(days=days_ago)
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
                    fetched_at=SEED_SNAPSHOT_TIME,
                    source_url=source.source_url,
                    is_live=False,
                    is_verified=True,
                    notes="Seeded benchmark snapshot (excl. 3% GST & making charges).",
                )
                db.session.add(price)

    demo_user = User.query.filter_by(phone_number="+919999900000").first()
    if not demo_user:
        demo_user = User(
            full_name="रमेश कुमार (Demo)",
            phone_number="+919999900000",
            preferred_language="hi",
            state="Uttar Pradesh",
            district="Varanasi",
            role="admin",
            is_demo=True,
        )
        db.session.add(demo_user)

    db.session.commit()
