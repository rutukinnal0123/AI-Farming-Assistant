# AI Farming Assistant (AgriMitra) — Multimodal RAG Advisory Platform

An AI-powered bilingual (**English & Malayalam**) agricultural advisory web app built with **FastAPI**, **Streamlit**, **ChromaDB**, **Google Gemini 2.5 Flash**, **Hugging Face Embeddings (`BAAI/bge-small-en-v1.5`)**, **SQLAlchemy** (PostgreSQL / Supabase with automatic SQLite fallback), and **JWT authentication**.

---

## Key Features

- **Grounded RAG Knowledge Base (`2,812` chunks):**
  - Indexes **13 Kerala agricultural PDF publications** (**1,067 unique pages** covering crops, pests, NPK/nutrient management, irrigation, organic farming, and problematic soils) in `backend/rag/chroma_db/`.
  - Embeddings use `BAAI/bge-small-en-v1.5` (lazy-loaded with local-cache-first retry so startup avoids unnecessary network stalls).
  - Retrieved context is **hard-capped at `6,000` characters** and prompted to return concise **`<150`-word** actionable advice with exact dosages (`g/ml/kg`) where supported by the documents.
- **Multimodal Voice Interaction (No Top-Level Whisper Freeze):**
  - **Primary STT:** Gemini Multimodal Audio transcription (`.wav`, `.mp3`, `.m4a`, `.ogg`, `.webm`) via Streamlit `st.audio_input` or file upload.
  - **Offline Fallback:** Lazy-loaded local CPU Whisper `base` only if Gemini STT is unavailable.
  - **TTS:** In-memory **Base64 MP3** (`audio_base64`) returned directly to the Streamlit frontend (matching `frontend/app.py`).
- **Native Bilingual Support (No `deep-translator`):**
  - Removed brittle `deep-translator` HTTP calls (which suffered HTTP 429 crashes).
  - Uses lightweight Malayalam Unicode script detection (`\u0D00-\u0D7F`) + native Gemini Malayalam/English generation, paired with a full bilingual Streamlit UI.
- **Database Reliability & Security:**
  - `backend/database.py` probes `DATABASE_URL` (PostgreSQL/Supabase) with a **3-second timeout** and automatically falls back to local **SQLite** if unset or unreachable.
  - `backend/security.py` reads `SECRET_KEY` from the environment (ephemeral random key fallback for local dev only).
  - JWT-scoped ownership checks across **multi-farm CRUD** (`POST/GET/PUT/DELETE /farms`), **activities**, **reminders** (`POST/GET/PUT/DELETE /reminders`), and newest-first **chat history**.
- **Live Weather Integration:**
  - Exposes `GET /weather/{district}` (OpenWeatherMap) and fuses weather context (temperature, humidity, rainfall status) into advisory prompts.
- **Optional CNN Disease Detection Module:**
  - `backend/cnn/routes.py` is safely mounted when TensorFlow/Keras dependencies are installed (model weights are tracked via Git LFS).

---

## Project Structure

```text
AI-Farming-Assistant/
├── backend/
│   ├── app.py                      # FastAPI app, /health, /weather/{district}, JWT-scoped CRUD
│   ├── auth.py                     # /auth/login JWT endpoint
│   ├── chat.py                     # /chat/ and /chat/voice (farm_id aware, audio_base64)
│   ├── crud.py                     # Farmer, Farm, Activity, Reminder, ChatHistory CRUD
│   ├── database.py                 # PostgreSQL/Supabase + 3s timeout SQLite fallback
│   ├── models.py                   # SQLAlchemy ORM models
│   ├── schemas.py                  # Pydantic v2 schemas
│   ├── security.py                 # bcrypt hashing + env-driven JWT auth
│   ├── requirements.txt            # Full backend/frontend dependencies
│   ├── documents/                  # 13 Kerala agricultural reference PDFs (1,067 pages)
│   ├── rag/
│   │   ├── chroma_db/              # Persisted ChromaDB vector store (2,812 indexed chunks)
│   │   ├── embeddings.py           # Reproducible PDF -> ChromaDB ingestion script
│   │   └── retriever.py            # Lazy local-cache-first retriever + chunk counter
│   ├── services/
│   │   ├── activity_service.py     # Keyword farming activity auto-logger
│   │   ├── ai_service.py           # Gemini 2.5 Flash advisory (6,000-char cap, <150 words)
│   │   ├── translation_service.py  # Native script language detection (no deep-translator)
│   │   ├── voice_service.py        # Gemini Audio STT + lazy Whisper fallback + Base64 TTS
│   │   └── weather_service.py      # OpenWeatherMap client
│   └── cnn/                        # Optional EfficientNetB3 disease classifier (Git LFS)
├── frontend/
│   └── app.py                      # Full bilingual English/Malayalam Streamlit UI
├── Diagrams/                       # Architecture & UML diagrams
├── tests/
│   └── test_backend.py             # Automated Pytest verification suite (9/9 passing)
└── README.md
```

---

## Verification & Limitations

- **Verified via `pytest tests/test_backend.py -v` (`9/9` passed):**
  - Zero `deep-translator` references; Malayalam/English script detection verified.
  - RAG context cap (`<= 6,000` chars) and prompt rules (`<150` words, `g/ml/kg`, native language) verified.
  - Persisted ChromaDB verified at **`2,812` chunks** across `13` PDFs (`1,067` unique pages).
  - SQLite fallback verified when `DATABASE_URL` is unset.
  - Gemini STT primary path, lazy Whisper offline fallback, and Base64 TTS verified (mocked API calls).
  - FastAPI routes verified against `frontend/app.py` contract (`/weather/{district}`, `audio_base64`, `farm_id`, full farm/reminder CRUD).
- **Limitations:**
  - Static 13-PDF Kerala corpus (`2,812` chunks) lacks automated RAG evaluation benchmarks (`Recall@k`, `MRR`, `RAGAS`), IoT soil sensor integration, and live market prices.
  - End-to-end cloud voice latency depends on network speed and Gemini API response time (formal wall-clock latency benchmarks against local Whisper are not committed in this repo).

---

## How to Run

### 1. Clone & Install
```bash
git clone https://github.com/rutukinnal0123/AI-Farming-Assistant.git
cd AI-Farming-Assistant
pip install -r backend/requirements.txt
```

### 2. Configure `backend/.env`
```env
GOOGLE_API_KEY=your_gemini_api_key
SECRET_KEY=your_long_random_jwt_secret
WEATHER_API_KEY=your_openweathermap_api_key
# Optional (falls back to local SQLite if omitted or unreachable):
# DATABASE_URL=postgresql://user:password@host:5432/dbname
```

### 3. Start Backend & Frontend
```bash
# Terminal 1: FastAPI backend (http://127.0.0.1:8000/docs)
cd backend
uvicorn app:app --reload

# Terminal 2: Streamlit frontend (http://localhost:8501)
cd frontend
streamlit run app.py
```

### 4. Run Tests
```bash
pytest tests/test_backend.py -v
```
