"""Context-aware AgriMitra advisory service with capped RAG context and native bilingual output."""

import logging
import os

from dotenv import load_dotenv

from services.translation_service import normalize_language
from services.weather_service import get_weather

load_dotenv()
logger = logging.getLogger(__name__)

GEMINI_MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
MAX_CONTEXT_CHARS = 6000
MAX_RESPONSE_WORDS = 150

_gemini_model = None


def _get_api_key() -> str:
    return (os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY") or "").strip()


def _get_gemini_model():
    global _gemini_model
    api_key = _get_api_key()
    if not api_key:
        raise RuntimeError("GOOGLE_API_KEY / GEMINI_API_KEY not configured.")
    if _gemini_model is None:
        import google.generativeai as genai

        genai.configure(api_key=api_key)
        _gemini_model = genai.GenerativeModel(GEMINI_MODEL_NAME)
    return _gemini_model


def truncate_context(text: str, max_chars: int = MAX_CONTEXT_CHARS) -> str:
    """Hard-cap retrieved RAG context so prompts stay fast, focused, and token-bounded."""
    if not text or len(text) <= max_chars:
        return text or ""
    return text[:max_chars].rsplit(" ", 1)[0]


def build_context(question: str, max_chars: int = MAX_CONTEXT_CHARS) -> tuple[str, bool]:
    """Lazily retrieve and truncate relevant Kerala agricultural knowledge chunks."""
    try:
        from rag.retriever import retrieve_documents

        docs = retrieve_documents(question)
    except Exception as exc:
        logger.warning("RAG retrieval unavailable (%s); continuing with general knowledge.", exc)
        return "", False

    if not docs:
        return "", False

    joined = "\n\n".join(doc.page_content for doc in docs if getattr(doc, "page_content", ""))
    capped = truncate_context(joined, max_chars=max_chars)
    return capped, bool(capped)


def build_farmer_context(farmer=None, farm=None, activities=None, reminders=None):
    weather = None
    if farmer and getattr(farmer, "district", None):
        weather = get_weather(farmer.district)

    farmer_context = ""
    if farmer:
        farmer_context += (
            f"Name: {farmer.name}\n"
            f"District: {farmer.district}\n"
            f"Village: {farmer.village}\n"
            f"Preferred Language: {farmer.language}\n"
        )

    if farm:
        farmer_context += (
            f"\nFarm Name: {farm.farm_name}\n"
            f"Crop: {farm.crop}\n"
            f"Crop Stage: {farm.crop_stage}\n"
            f"Land Size: {farm.land_size} acres\n"
            f"Soil Type: {farm.soil_type}\n"
            f"Irrigation: {farm.irrigation}\n"
        )

    activity_context = ""
    if activities:
        activity_context = "\n".join(
            f"- {a.activity_type}: {a.description}" for a in activities[-10:]
        )

    reminder_context = ""
    if reminders:
        reminder_context = "\n".join(f"- {r.title}" for r in reminders[-10:])

    return farmer_context, activity_context, reminder_context, weather


def build_prompt(
    question: str,
    farmer_context: str,
    activity_context: str,
    reminder_context: str,
    weather,
    rag_context: str,
    rag_found: bool,
    response_language: str,
) -> str:
    lang = normalize_language(response_language)
    knowledge_block = (
        f"Agricultural Knowledge (max {MAX_CONTEXT_CHARS} chars):\n{rag_context}\n"
        "Use ONLY the agricultural knowledge above when dosages or treatments are stated; do not invent facts."
        if rag_found
        else "No matching knowledge-base chunk was retrieved; answer using reliable general agricultural knowledge and note that briefly."
    )

    return f"""You are AgriMitra, a practical AI farming assistant for Kerala farmers.

Farmer & Farm Context:
{farmer_context or "Not provided"}

Current Weather:
{weather or "Unavailable"}

Recent Activities:
{activity_context or "None logged"}

Pending Reminders:
{reminder_context or "None pending"}

{knowledge_block}

Farmer Question:
{question}

Strict Response Rules:
1. Respond natively in {lang}. (Do NOT translate English labels awkwardly if responding in Malayalam.)
2. Keep the entire response concise: under {MAX_RESPONSE_WORDS} words, using short bullet points.
3. Give exact dosage guidance (g/ml/kg per liter or per plant/acre) ONLY when supported by the agricultural knowledge or standard safe guidelines.
4. Factor in current weather (e.g., postpone spraying if rain is expected; warn about fungal risk in high humidity).
5. Mention safety precautions and advise visiting the nearest Krishi Bhavan for severe outbreaks.
6. Do NOT mention internal document names or RAG retrieval.
"""


def ask_ai(
    question: str,
    farmer=None,
    farm=None,
    activities=None,
    reminders=None,
    response_language: str | None = None,
) -> str:
    rag_context, rag_found = build_context(question)
    farmer_context, activity_context, reminder_context, weather = build_farmer_context(
        farmer=farmer,
        farm=farm,
        activities=activities,
        reminders=reminders,
    )
    target_lang = response_language or getattr(farmer, "language", None) or "English"
    prompt = build_prompt(
        question=question,
        farmer_context=farmer_context,
        activity_context=activity_context,
        reminder_context=reminder_context,
        weather=weather,
        rag_context=rag_context,
        rag_found=rag_found,
        response_language=target_lang,
    )
    model = _get_gemini_model()
    response = model.generate_content(prompt)
    return (getattr(response, "text", "") or "").strip()
