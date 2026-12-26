"""Automated verification tests for AI Farming Assistant backend upgrades."""

import base64
import importlib
import sys
import tempfile
import types
from pathlib import Path
from unittest.mock import MagicMock, patch

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


def test_no_deep_translator_in_translation_service():
    src = (BACKEND_DIR / "services" / "translation_service.py").read_text(encoding="utf-8")
    assert "deep_translator" not in src
    assert "GoogleTranslator" not in src


def test_language_detection_malayalam_and_english():
    from services.translation_service import detect_language, normalize_language

    assert detect_language("തെങ്ങിന് വളം എത്ര ഇടണം?") == "Malayalam"
    assert detect_language("How much fertilizer should I apply to coconut palms?") == "English"
    assert normalize_language("ml") == "Malayalam"
    assert normalize_language("Malayalam") == "Malayalam"
    assert normalize_language("en") == "English"


def test_ai_service_context_cap_and_prompt_rules():
    from services.ai_service import (
        MAX_CONTEXT_CHARS,
        MAX_RESPONSE_WORDS,
        build_prompt,
        truncate_context,
    )

    long_text = ("word " * 2000).strip()
    truncated = truncate_context(long_text)
    assert len(truncated) <= MAX_CONTEXT_CHARS
    assert len(truncated) > MAX_CONTEXT_CHARS - 20

    prompt = build_prompt(
        question="തെങ്ങിൽ ഇല മഞ്ഞളിപ്പ് മാറ്റാൻ എന്ത് ചെയ്യണം?",
        farmer_context="District: Ernakulam\nCrop: Coconut",
        activity_context="- Irrigation: Watered 5 palms",
        reminder_context="- Apply NPK",
        weather={"temperature": 31, "humidity": 84},
        rag_context="Apply 500g urea per palm.",
        rag_found=True,
        response_language="Malayalam",
    )
    assert "Respond natively in Malayalam" in prompt
    assert f"under {MAX_RESPONSE_WORDS} words" in prompt
    assert "g/ml/kg" in prompt
    assert "Krishi Bhavan" in prompt


def test_chromadb_has_real_indexed_chunks():
    from rag.retriever import count_indexed_chunks

    chunk_count = count_indexed_chunks()
    assert chunk_count == 2812, f"Expected 2812 indexed chunks, got {chunk_count}"


def test_sqlite_fallback_when_database_url_unset(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    if "database" in sys.modules:
        db_mod = importlib.reload(sys.modules["database"])
    else:
        db_mod = importlib.import_module("database")
    assert db_mod.IS_SQLITE is True
    assert db_mod.DATABASE_URL.startswith("sqlite:///")


def test_voice_service_gemini_stt_and_whisper_fallback():
    from services import voice_service

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        f.write(b"RIFFfakewav")
        tmp_path = f.name

    try:
        # Primary Gemini STT path
        with patch.object(voice_service, "_transcribe_with_gemini", return_value="When should I irrigate?"):
            text, engine = voice_service.speech_to_text(tmp_path, mime_type="audio/wav")
            assert text == "When should I irrigate?"
            assert engine == "gemini"

        # Offline Whisper fallback when Gemini STT raises
        with (
            patch.object(voice_service, "_transcribe_with_gemini", side_effect=RuntimeError("offline")),
            patch.object(voice_service, "_transcribe_with_whisper", return_value="Fallback transcript"),
        ):
            text, engine = voice_service.speech_to_text(tmp_path, mime_type="audio/wav")
            assert text == "Fallback transcript"
            assert engine == "whisper"
    finally:
        Path(tmp_path).unlink(missing_ok=True)


def test_voice_service_base64_tts_with_mock_gtts(monkeypatch):
    from services import voice_service

    class FakeTTS:
        def __init__(self, text, lang):
            self.text = text
            self.lang = lang

        def write_to_fp(self, buf):
            buf.write(f"MP3:{self.lang}:{self.text}".encode("utf-8"))

    fake_gtts_mod = types.SimpleNamespace(gTTS=FakeTTS)
    monkeypatch.setitem(sys.modules, "gtts", fake_gtts_mod)

    b64 = voice_service.text_to_speech_base64("Hello farmer", language="ml")
    assert base64.b64decode(b64).decode("utf-8") == "MP3:ml:Hello farmer"


def test_voice_service_has_no_top_level_whisper_load():
    src = (BACKEND_DIR / "services" / "voice_service.py").read_text(encoding="utf-8")
    assert "\nmodel = whisper.load_model" not in src


def test_backend_routes_match_frontend_contract():
    """Verify key endpoints and signatures without requiring external secrets."""
    app_src = (BACKEND_DIR / "app.py").read_text(encoding="utf-8")
    chat_src = (BACKEND_DIR / "chat.py").read_text(encoding="utf-8")

    for route in [
        '@app.get("/health")',
        '@app.get("/weather/{district}")',
        '@app.post("/farms"',
        '@app.put("/farms/{farm_id}"',
        '@app.delete("/farms/{farm_id}"',
        '@app.post("/activities"',
        '@app.get("/farms/{farm_id}/activities"',
        '@app.post("/reminders"',
        '@app.put("/reminders/{reminder_id}"',
        '@app.delete("/reminders/{reminder_id}"',
        '@app.get("/farmers/{farmer_id}/chat-history"',
    ]:
        assert route in app_src, f"Missing route in backend/app.py: {route}"

    assert "audio_base64" in chat_src
    assert "farm_id" in chat_src
    assert "translate_to_malayalam" not in chat_src
    assert "translate_to_english" not in chat_src
