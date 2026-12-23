from flask import Blueprint, current_app, jsonify, request

from app.models import PriceSource, Product
from app.services.price_service import (
    compare_rate_with_benchmark,
    get_all_india_city_directory,
    get_latest_rates,
    get_locations_catalogue,
    get_price_history,
    get_reference_rate,
)
from app.utils.auth import error_response

prices_bp = Blueprint("prices", __name__, url_prefix="/api/v1/prices")


@prices_bp.get("/locations")
def locations():
    return jsonify({"success": True, **get_locations_catalogue()}), 200


@prices_bp.get("/directory")
def city_directory():
    q = request.args.get("q")
    return jsonify({"success": True, **get_all_india_city_directory(q)}), 200


@prices_bp.get("/latest")
def latest_prices():
    product = request.args.get("product")
    purity = request.args.get("purity")
    unit = request.args.get("unit")
    state = request.args.get("state")
    city = request.args.get("city")

    if product and purity:
        rate = get_reference_rate(product, purity, target_unit=unit, state=state, city=city)
        if not rate:
            return error_response(
                "INSUFFICIENT_PRICE_DATA",
                "No matching reference price available for this product and purity.",
                404,
            )
        return jsonify({"success": True, "rate": rate}), 200

    rates = get_latest_rates(product_slug=product, purity=purity, unit=unit, state=state, city=city)
    return jsonify({"success": True, "rates": rates}), 200


@prices_bp.get("/history")
def price_history():
    product = request.args.get("product", "gold")
    purity = request.args.get("purity", "22K" if product == "gold" else "999")
    days = min(max(int(request.args.get("days", 7)), 1), 90)
    state = request.args.get("state")
    city = request.args.get("city")
    history = get_price_history(product, purity, days=days, state=state, city=city)
    return jsonify({
        "success": True,
        "product": product,
        "purity": purity,
        "history": history,
    }), 200


@prices_bp.get("/sources")
def price_sources():
    sources = PriceSource.query.order_by(PriceSource.priority.asc()).all()
    products = Product.query.order_by(Product.is_active.desc(), Product.slug.asc()).all()
    return jsonify({
        "success": True,
        "sources": [s.to_dict() for s in sources],
        "products": [p.to_dict() for p in products],
    }), 200


@prices_bp.get("/compare")
def compare_price():
    product = request.args.get("product", "gold")
    purity = request.args.get("purity")
    billed_rate = request.args.get("billed_rate")
    unit = request.args.get("unit", "10g" if product == "gold" else "g")
    state = request.args.get("state")
    city = request.args.get("city")

    if billed_rate is None:
        return error_response("MISSING_BILLED_RATE", "Query parameter 'billed_rate' is required.", 400)
    try:
        float(billed_rate)
    except ValueError:
        return error_response("INVALID_BILLED_RATE", "billed_rate must be a valid number.", 400)

    comparison = compare_rate_with_benchmark(
        product_slug=product,
        purity=purity,
        billed_rate=billed_rate,
        billed_rate_unit=unit,
        review_threshold_pct=current_app.config.get("RATE_REVIEW_THRESHOLD_PCT", "5.0"),
        state=state,
        city=city,
    )
    return jsonify({"success": True, "comparison": comparison}), 200
