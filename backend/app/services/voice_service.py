from app.services.ai_service import SUPPORTED_LANGUAGES


def get_voice_capabilities() -> dict:
    return {
        "server_stt_configured": False,
        "server_tts_configured": False,
        "recommended_client_mode": "web_speech_api",
        "supported_languages": [
            {"code": code, **meta} for code, meta in SUPPORTED_LANGUAGES.items()
        ],
        "notes": (
            "MVP uses browser Web Speech API (SpeechRecognition & SpeechSynthesis) for instant "
            "low-cost voice input and Hindi/English audio playback. Server-side STT/TTS adapters "
            "can be plugged in here for regional dialects without changing the API contract."
        ),
    }
