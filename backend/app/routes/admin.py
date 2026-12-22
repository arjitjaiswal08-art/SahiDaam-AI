from flask import Blueprint, current_app, g, jsonify, request

from app.extensions import db
from app.models import AuditLog, Bill, BillAnalysis, MarketPrice, PriceSource, Product, User
from app.utils.auth import error_response, jwt_required

admin_bp = Blueprint("admin", __name__, url_prefix="/api/v1/admin")


@admin_bp.get("/overview")
@jwt_required
def overview():
    if g.current_user.role != "admin":
        return error_response("FORBIDDEN", "Admin access required.", 403)

    sources = PriceSource.query.order_by(PriceSource.priority.asc()).all()
    recent_logs = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(15).all()

    return jsonify({
        "success": True,
        "stats": {
            "total_users": User.query.count(),
            "total_bills": Bill.query.count(),
            "total_analyses": BillAnalysis.query.count(),
            "active_products": Product.query.filter_by(is_active=True).count(),
            "total_price_records": MarketPrice.query.count(),
            "gemini_configured": bool(current_app.config.get("GEMINI_API_KEY")),
            "live_price_api_configured": bool(current_app.config.get("LIVE_PRICE_API_URL")),
        },
        "sources": [s.to_dict() for s in sources],
        "recent_audit_logs": [
            {
                "id": log.id,
                "action": log.action,
                "resource_type": log.resource_type,
                "resource_id": log.resource_id,
                "created_at": log.created_at.isoformat() if log.created_at else None,
            }
            for log in recent_logs
        ],
    }), 200


@admin_bp.patch("/sources/<source_id>")
@jwt_required
def update_source(source_id: str):
    if g.current_user.role != "admin":
        return error_response("FORBIDDEN", "Admin access required.", 403)

    source = db.session.get(PriceSource, source_id)
    if not source:
        return error_response("SOURCE_NOT_FOUND", "Price source not found.", 404)

    data = request.get_json(silent=True) or {}
    if "is_active" in data:
        source.is_active = bool(data["is_active"])
    if "priority" in data:
        source.priority = int(data["priority"])

    db.session.add(AuditLog(
        user_id=g.current_user.id,
        action="admin.source_updated",
        resource_type="price_source",
        resource_id=source.id,
        metadata_json={"is_active": source.is_active, "priority": source.priority},
    ))
    db.session.commit()
    return jsonify({"success": True, "source": source.to_dict()}), 200
