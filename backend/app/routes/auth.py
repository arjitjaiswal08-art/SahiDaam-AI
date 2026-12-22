import re
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from flask import Blueprint, current_app, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db
from app.models import AuditLog, OtpCode, User
from app.utils.auth import create_tokens, decode_token, error_response, jwt_required

auth_bp = Blueprint("auth", __name__, url_prefix="/api/v1")


def _normalize_phone(raw: str | None) -> str | None:
    if not raw:
        return None
    cleaned = re.sub(r"[^\d+]", "", raw.strip())
    if re.fullmatch(r"\d{10}", cleaned):
        return f"+91{cleaned}"
    if re.fullmatch(r"\+91\d{10}", cleaned):
        return cleaned
    if re.fullmatch(r"\+\d{10,15}", cleaned):
        return cleaned
    return None


@auth_bp.post("/auth/send-otp")
def send_otp():
    data = request.get_json(silent=True) or {}
    phone = _normalize_phone(data.get("phone_number"))
    if not phone:
        return error_response("INVALID_PHONE", "Please enter a valid 10-digit Indian mobile number.", 400)

    otp = f"{secrets.randbelow(900000) + 100000}"
    code_hash = generate_password_hash(otp)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)
    record = OtpCode(
        phone_number=phone,
        code_hash=code_hash,
        expires_at=expires_at,
    )
    db.session.add(record)
    db.session.commit()

    # Signed stateless OTP token so verification also works across serverless instances
    otp_token = jwt.encode(
        {
            "phone": phone,
            "code_hash": code_hash,
            "type": "otp_challenge",
            "exp": expires_at,
        },
        current_app.config["JWT_SECRET_KEY"],
        algorithm="HS256",
    )

    payload = {
        "success": True,
        "message": "OTP sent successfully.",
        "phone_number": phone,
        "otp_token": otp_token,
        "expires_in_seconds": 600,
    }
    if current_app.config.get("DEV_OTP_ECHO"):
        payload["dev_otp"] = otp
        payload["dev_note"] = "Local dev mode: SMS gateway is not connected, so OTP is echoed here."
    return jsonify(payload), 200


@auth_bp.post("/auth/verify-otp")
def verify_otp():
    data = request.get_json(silent=True) or {}
    phone = _normalize_phone(data.get("phone_number"))
    otp = str(data.get("otp") or "").strip()
    otp_token = data.get("otp_token")
    if not phone or not otp:
        return error_response("INVALID_INPUT", "Mobile number and OTP are required.", 400)

    verified = False
    record = (
        OtpCode.query.filter_by(phone_number=phone, used=False)
        .order_by(OtpCode.created_at.desc())
        .first()
    )
    now = datetime.now(timezone.utc)
    if record:
        exp = record.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        if exp < now:
            return error_response("OTP_EXPIRED", "OTP has expired. Please request a new OTP.", 400)
        if record.attempts >= 5:
            return error_response("OTP_LOCKED", "Too many wrong attempts. Please request a new OTP.", 429)
        record.attempts += 1
        if not check_password_hash(record.code_hash, otp):
            db.session.commit()
            return error_response("INVALID_OTP", "Incorrect OTP. Please try again.", 400)
        record.used = True
        verified = True
    elif otp_token:
        try:
            challenge = jwt.decode(
                otp_token,
                current_app.config["JWT_SECRET_KEY"],
                algorithms=["HS256"],
            )
            if challenge.get("type") != "otp_challenge" or challenge.get("phone") != phone:
                return error_response("INVALID_OTP", "Invalid OTP challenge.", 400)
            if not check_password_hash(challenge.get("code_hash", ""), otp):
                return error_response("INVALID_OTP", "Incorrect OTP. Please try again.", 400)
            verified = True
        except jwt.ExpiredSignatureError:
            return error_response("OTP_EXPIRED", "OTP has expired. Please request a new OTP.", 400)
        except jwt.InvalidTokenError:
            return error_response("INVALID_OTP", "Invalid OTP challenge.", 400)

    if not verified:
        return error_response("OTP_NOT_FOUND", "No active OTP found. Please request a new OTP.", 400)
    user = User.query.filter_by(phone_number=phone).first()
    if not user:
        user = User(
            phone_number=phone,
            full_name=(data.get("full_name") or "SahiDaam User").strip()[:120],
            preferred_language=(data.get("preferred_language") or "hi")[:12],
            state=(data.get("state") or "Uttar Pradesh")[:80],
            district=(data.get("district") or None),
        )
        db.session.add(user)
        db.session.flush()

    db.session.add(AuditLog(user_id=user.id, action="auth.verify_otp", resource_type="user", resource_id=user.id))
    db.session.commit()

    tokens = create_tokens(user)
    return jsonify({"success": True, **tokens, "user": user.to_dict()}), 200


@auth_bp.post("/auth/demo")
def demo_login():
    """Convenience endpoint to explore the MVP without waiting for an SMS provider."""
    user = User.query.filter_by(phone_number="+919999900000").first()
    if not user:
        user = User(
            full_name="Ayodhya Jaiswal",
            phone_number="+919999900000",
            preferred_language="hi",
            state="Uttar Pradesh",
            district="Varanasi",
            role="admin",
            is_demo=True,
        )
        db.session.add(user)
        db.session.commit()

    tokens = create_tokens(user)
    return jsonify({"success": True, **tokens, "user": user.to_dict()}), 200


@auth_bp.post("/auth/refresh")
def refresh_token():
    data = request.get_json(silent=True) or {}
    token = data.get("refresh_token")
    if not token:
        return error_response("MISSING_TOKEN", "Refresh token is required.", 400)
    try:
        payload = decode_token(token, "refresh")
    except jwt.InvalidTokenError:
        return error_response("INVALID_TOKEN", "Invalid or expired refresh token.", 401)

    user = db.session.get(User, payload["sub"])
    if not user:
        return error_response("USER_NOT_FOUND", "User not found.", 404)
    tokens = create_tokens(user)
    return jsonify({"success": True, **tokens}), 200


@auth_bp.post("/auth/logout")
@jwt_required
def logout():
    db.session.add(AuditLog(user_id=g.current_user.id, action="auth.logout", resource_type="user", resource_id=g.current_user.id))
    db.session.commit()
    return jsonify({"success": True, "message": "Logged out successfully."}), 200


@auth_bp.get("/users/me")
@jwt_required
def get_me():
    return jsonify({"success": True, "user": g.current_user.to_dict()}), 200


@auth_bp.patch("/users/me")
@jwt_required
def update_me():
    data = request.get_json(silent=True) or {}
    user = g.current_user
    if "full_name" in data and data["full_name"] is not None:
        user.full_name = str(data["full_name"]).strip()[:120] or user.full_name
    if "preferred_language" in data and data["preferred_language"] in (
        "hi", "en", "bho", "mr", "ta", "te", "bn", "gu", "kn", "ml", "pa", "or"
    ):
        user.preferred_language = data["preferred_language"]
    if "state" in data and data["state"] is not None:
        user.state = str(data["state"]).strip()[:80]
    if "district" in data:
        user.district = str(data["district"]).strip()[:80] if data["district"] else None
    if "role" in data and data["role"] in ("user", "consumer", "merchant") and user.role != "admin":
        user.role = data["role"]
    db.session.commit()
    return jsonify({"success": True, "user": user.to_dict()}), 200
