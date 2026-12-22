from datetime import datetime, timezone
from functools import wraps

import jwt
from flask import current_app, g, jsonify, request

from app.extensions import db
from app.models import User


def create_tokens(user: User) -> dict:
    now = datetime.now(timezone.utc)
    secret = current_app.config["JWT_SECRET_KEY"]
    access_payload = {
        "sub": user.id,
        "role": user.role,
        "type": "access",
        "iat": now,
        "exp": now + current_app.config["JWT_ACCESS_EXPIRES"],
    }
    refresh_payload = {
        "sub": user.id,
        "type": "refresh",
        "iat": now,
        "exp": now + current_app.config["JWT_REFRESH_EXPIRES"],
    }
    return {
        "access_token": jwt.encode(access_payload, secret, algorithm="HS256"),
        "refresh_token": jwt.encode(refresh_payload, secret, algorithm="HS256"),
    }


def decode_token(token: str, expected_type: str = "access") -> dict:
    payload = jwt.decode(
        token,
        current_app.config["JWT_SECRET_KEY"],
        algorithms=["HS256"],
    )
    if payload.get("type") != expected_type:
        raise jwt.InvalidTokenError("Unexpected token type")
    return payload


def _extract_bearer() -> str | None:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header.split(" ", 1)[1].strip()
    return None


def jwt_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = _extract_bearer()
        if not token:
            return jsonify({
                "success": False,
                "error": {"code": "UNAUTHORIZED", "message": "Authentication token required."},
            }), 401
        try:
            payload = decode_token(token, "access")
        except jwt.ExpiredSignatureError:
            return jsonify({
                "success": False,
                "error": {"code": "TOKEN_EXPIRED", "message": "Session expired. Please log in again."},
            }), 401
        except jwt.InvalidTokenError:
            return jsonify({
                "success": False,
                "error": {"code": "INVALID_TOKEN", "message": "Invalid authentication token."},
            }), 401

        user = db.session.get(User, payload["sub"])
        if not user:
            return jsonify({
                "success": False,
                "error": {"code": "USER_NOT_FOUND", "message": "User account not found."},
            }), 401

        g.current_user = user
        return fn(*args, **kwargs)

    return wrapper


def error_response(code: str, message: str, status: int = 400):
    return jsonify({"success": False, "error": {"code": code, "message": message}}), status
