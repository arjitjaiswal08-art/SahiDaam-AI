from flask import Blueprint, g, jsonify, request

from app.extensions import db
from app.models import AiConversation, AiMessage, Bill
from app.services.ai_service import SUPPORTED_LANGUAGES, answer_user_question, generate_bill_explanation
from app.services.voice_service import get_voice_capabilities
from app.utils.auth import error_response, jwt_required

ai_bp = Blueprint("ai", __name__, url_prefix="/api/v1/ai")


@ai_bp.get("/languages")
def list_languages():
    return jsonify({
        "success": True,
        "languages": [{"code": c, **m} for c, m in SUPPORTED_LANGUAGES.items()],
    }), 200


@ai_bp.post("/explain")
@jwt_required
def explain_bill():
    data = request.get_json(silent=True) or {}
    bill_id = data.get("bill_id")
    language = data.get("language") or g.current_user.preferred_language or "hi"
    if not bill_id:
        return error_response("MISSING_BILL_ID", "bill_id is required.", 400)

    bill = Bill.query.filter_by(id=bill_id, user_id=g.current_user.id).first()
    if not bill or not bill.analyses:
        return error_response("ANALYSIS_NOT_FOUND", "Bill analysis not found. Please analyze the bill first.", 404)

    analysis = bill.analyses[0]
    explanation_text, model_version = generate_bill_explanation(
        bill.to_dict(include_details=False),
        analysis.breakdown_json,
        analysis.comparisons_json,
        language,
    )
    updated_map = dict(analysis.explanations_json or {})
    updated_map[language] = explanation_text
    analysis.explanations_json = updated_map
    db.session.commit()

    return jsonify({
        "success": True,
        "bill_id": bill.id,
        "language": language,
        "explanation": explanation_text,
        "model_version": model_version,
    }), 200


@ai_bp.post("/chat")
@jwt_required
def chat():
    data = request.get_json(silent=True) or {}
    message_text = (data.get("message") or "").strip()
    if not message_text:
        return error_response("EMPTY_MESSAGE", "Please enter or speak a question.", 400)

    bill_id = data.get("bill_id")
    language = data.get("language") or g.current_user.preferred_language or "hi"

    bill = None
    analysis_dict = None
    bill_dict = None
    if bill_id:
        bill = Bill.query.filter_by(id=bill_id, user_id=g.current_user.id).first()
        if not bill:
            return error_response("BILL_NOT_FOUND", "Selected bill not found.", 404)
        bill_dict = bill.to_dict(include_details=False)
        if bill.analyses:
            analysis_dict = bill.analyses[0].to_dict()

    conv = AiConversation.query.filter_by(
        user_id=g.current_user.id,
        bill_id=bill.id if bill else None,
    ).order_by(AiConversation.created_at.desc()).first()
    if not conv:
        title = f"Bill: {bill.shop_name or bill.bill_number or 'Invoice'}" if bill else "General SahiDaam Chat"
        conv = AiConversation(user_id=g.current_user.id, bill_id=bill.id if bill else None, title=title)
        db.session.add(conv)
        db.session.flush()

    user_msg = AiMessage(conversation_id=conv.id, role="user", content=message_text, language=language)
    db.session.add(user_msg)

    reply_text, model_version = answer_user_question(
        question=message_text,
        language=language,
        analysis_context=analysis_dict,
        bill_dict=bill_dict,
    )
    bot_msg = AiMessage(
        conversation_id=conv.id,
        role="assistant",
        content=reply_text,
        language=language,
        model_version=model_version,
    )
    db.session.add(bot_msg)
    db.session.commit()

    return jsonify({
        "success": True,
        "conversation_id": conv.id,
        "user_message": user_msg.to_dict(),
        "assistant_message": bot_msg.to_dict(),
    }), 200


@ai_bp.get("/conversations")
@jwt_required
def get_conversations():
    bill_id = request.args.get("bill_id")
    query = AiConversation.query.filter_by(user_id=g.current_user.id)
    if bill_id:
        query = query.filter_by(bill_id=bill_id)
    else:
        query = query.filter(AiConversation.bill_id.is_(None))
    conv = query.order_by(AiConversation.created_at.desc()).first()
    if not conv:
        return jsonify({"success": True, "conversation_id": None, "messages": []}), 200
    return jsonify({
        "success": True,
        "conversation_id": conv.id,
        "messages": [m.to_dict() for m in conv.messages],
    }), 200


@ai_bp.get("/voice/capabilities")
def voice_capabilities():
    return jsonify({"success": True, **get_voice_capabilities()}), 200


@ai_bp.post("/voice/transcribe")
@jwt_required
def voice_transcribe():
    return jsonify({
        "success": True,
        "mode": "client_web_speech_api",
        "message": "Server STT provider not configured; use the browser microphone (Web Speech API) for instant Hindi/English voice input.",
    }), 200


@ai_bp.post("/voice/speak")
@jwt_required
def voice_speak():
    return jsonify({
        "success": True,
        "mode": "client_web_speech_api",
        "message": "Server TTS provider not configured; use browser SpeechSynthesis for audio playback.",
    }), 200


@ai_bp.post("/translate")
@jwt_required
def translate_text():
    data = request.get_json(silent=True) or {}
    bill_id = data.get("bill_id")
    target_language = data.get("target_language") or "hi"
    if bill_id:
        bill = Bill.query.filter_by(id=bill_id, user_id=g.current_user.id).first()
        if bill and bill.analyses:
            analysis = bill.analyses[0]
            txt, mv = generate_bill_explanation(
                bill.to_dict(include_details=False),
                analysis.breakdown_json,
                analysis.comparisons_json,
                target_language,
            )
            return jsonify({"success": True, "language": target_language, "text": txt, "model_version": mv}), 200
    return jsonify({
        "success": True,
        "language": target_language,
        "text": data.get("text", ""),
        "note": "Connect GEMINI_API_KEY for free-form translation; bill explanations support hi, en, bho, mr, ta offline.",
    }), 200
