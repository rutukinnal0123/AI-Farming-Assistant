"""Multimodal STT (Gemini Audio primary + lazy local Whisper fallback) & Base64 TTS."""

import base64
import io
import logging
import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

SUPPORTED_AUDIO_MIME = {
    ".wav": "audio/wav",
    ".mp3": "audio/mp3",
    ".m4a": "audio/mp4",
    ".ogg": "audio/ogg",
    ".webm": "audio/webm",
}

GEMINI_MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
_whisper_model = None


def _get_api_key() -> str:
    return (os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY") or "").strip()


def _infer_mime_type(audio_path: str, mime_type: Optional[str] = None) -> str:
    if mime_type and mime_type.startswith("audio/"):
        return mime_type
    ext = Path(audio_path).suffix.lower()
    return SUPPORTED_AUDIO_MIME.get(ext, "audio/wav")


def _get_whisper_model():
    """Lazy-load CPU Whisper 'base' only when the offline fallback is invoked."""
    global _whisper_model
    if _whisper_model is None:
        import whisper

        logger.info("Loading local Whisper 'base' offline fallback model...")
        _whisper_model = whisper.load_model("base")
    return _whisper_model


def _transcribe_with_gemini(audio_path: str, mime_type: Optional[str] = None) -> str:
    import google.generativeai as genai

    api_key = _get_api_key()
    if not api_key:
        raise RuntimeError("GOOGLE_API_KEY / GEMINI_API_KEY not configured.")

    genai.configure(api_key=api_key)
    audio_bytes = Path(audio_path).read_bytes()
    if not audio_bytes:
        return ""

    resolved_mime = _infer_mime_type(audio_path, mime_type)
    model = genai.GenerativeModel(GEMINI_MODEL_NAME)
    prompt = (
        "Transcribe this farmer's spoken question accurately. "
        "Keep Malayalam speech in Malayalam script and English speech in English. "
        "Return ONLY the transcript text with no extra commentary."
    )
    response = model.generate_content(
        [
            prompt,
            {"mime_type": resolved_mime, "data": audio_bytes},
        ]
    )
    return (getattr(response, "text", "") or "").strip()


def _transcribe_with_whisper(audio_path: str) -> str:
    model = _get_whisper_model()
    result = model.transcribe(audio_path)
    return (result.get("text") or "").strip()


def speech_to_text(audio_path: str, mime_type: Optional[str] = None) -> tuple[str, str]:
    """Transcribe audio using Gemini multimodal STT, falling back to local Whisper if needed.

    Returns (transcript_text, engine_used).
    """
    try:
        transcript = _transcribe_with_gemini(audio_path, mime_type=mime_type)
        if transcript:
            return transcript, "gemini"
    except Exception as exc:
        logger.warning("Gemini STT failed (%s); trying offline Whisper fallback.", exc)

    transcript = _transcribe_with_whisper(audio_path)
    return transcript, "whisper"


def text_to_speech_base64(text: str, language: str = "en") -> str:
    """Synthesize MP3 speech in memory and return a Base64-encoded string."""
    clean_text = (text or "").strip()
    if not clean_text:
        return ""

    from gtts import gTTS

    lang_code = "ml" if language.strip().lower() in {"ml", "malayalam", "മലയാളം"} else "en"
    buf = io.BytesIO()
    tts = gTTS(text=clean_text, lang=lang_code)
    tts.write_to_fp(buf)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("ascii")
