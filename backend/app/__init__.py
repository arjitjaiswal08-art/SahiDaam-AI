from flask import Flask, jsonify, request
from flask_cors import CORS
from dotenv import load_dotenv

from app.config import Config
from app.extensions import db
from app.seed import seed_database


def create_app(config_class=Config) -> Flask:
    load_dotenv()
    app = Flask(__name__)
    app.config.from_object(config_class)

    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})
    db.init_app(app)

    from app.routes.admin import admin_bp
    from app.routes.ai import ai_bp
    from app.routes.auth import auth_bp
    from app.routes.bills import bills_bp
    from app.routes.invoices import invoices_bp
    from app.routes.prices import prices_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(bills_bp)
    app.register_blueprint(invoices_bp)
    app.register_blueprint(prices_bp)
    app.register_blueprint(ai_bp)
    app.register_blueprint(admin_bp)

    @app.get("/api/v1/health")
    def health():
        has_gemini = bool(app.config.get("GEMINI_API_KEY") or request.headers.get("X-Gemini-Key", "").strip())
        return jsonify({
            "success": True,
            "service": "SahiDaam AI API",
            "version": "1.0.0-mvp",
            "database": "connected",
            "providers": {
                "ocr_mode": "gemini_vision" if has_gemini else "local_editable_review",
                "ai_mode": "gemini_llm" if has_gemini else "deterministic_grounded_templates",
                "price_mode": "live_api" if app.config.get("LIVE_PRICE_API_URL") else "ibja_benchmark_snapshot",
            },
        }), 200

    with app.app_context():
        db.create_all()
        seed_database()

    return app
