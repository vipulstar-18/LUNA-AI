from dataclasses import dataclass

from app.config import get_settings


@dataclass(frozen=True)
class VoiceStatus:
    wake_word: str
    stt_backend: str
    tts_backend: str
    microphone_requires_user_start: bool = True
    hidden_recording_allowed: bool = False


class VoiceService:
    def status(self) -> VoiceStatus:
        settings = get_settings()
        return VoiceStatus(
            wake_word=settings.wake_word,
            stt_backend=settings.voice_stt_backend,
            tts_backend=settings.voice_tts_backend,
        )

    def synthesize_text(self, text: str) -> dict:
        return {"text": text, "backend": get_settings().voice_tts_backend, "status": "queued_or_native"}


voice_service = VoiceService()
