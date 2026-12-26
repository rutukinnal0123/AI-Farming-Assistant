from datetime import date
import os
from pathlib import Path
import shutil
import tempfile
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

import crud
import schemas
from database import SessionLocal
from security import get_current_farmer
from services.activity_service import detect_activity
from services.ai_service import ask_ai
from services.translation_service import detect_language
from services.voice_service import SUPPORTED_AUDIO_MIME, speech_to_text, text_to_speech_base64

router = APIRouter(prefix="/chat", tags=["AI Chat"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class ChatRequest(BaseModel):
    message: str
    farm_id: Optional[int] = None


def _resolve_active_farm(db: Session, farmer_id: int, farm_id: Optional[int]):
    if farm_id is not None:
        farm = crud.get_farm(db, farm_id)
        if not farm or farm.farmer_id != farmer_id:
            raise HTTPException(status_code=404, detail="Farm not found for this farmer.")
        return farm
    farms = crud.get_farmer_farms(db, farmer_id)
    return farms[0] if farms else None


def _log_detected_activity(db: Session, farm, message: str):
    if not farm:
        return
    activity = detect_activity(message)
    if activity:
        crud.create_activity(
            db,
            schemas.ActivityCreate(
                farm_id=farm.id,
                activity_type=activity["activity_type"],
                description=activity["description"],
                quantity=None,
                unit=None,
                activity_date=date.today(),
            ),
        )


@router.post("/")
def chat(
    request: ChatRequest,
    current_farmer=Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    farm = _resolve_active_farm(db, current_farmer.id, request.farm_id)
    activities = crud.get_farm_activities(db, farm.id) if farm else []
    reminders = crud.get_farm_reminders(db, farm.id) if farm else []

    _log_detected_activity(db, farm, request.message)

    detected_lang = detect_language(request.message)
    response_lang = detected_lang if detected_lang == "Malayalam" else (current_farmer.language or "English")

    try:
        answer = ask_ai(
            question=request.message,
            farmer=current_farmer,
            farm=farm,
            activities=activities,
            reminders=reminders,
            response_language=response_lang,
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"AI service unavailable: {exc}")

    crud.save_chat(
        db,
        schemas.ChatHistoryCreate(
            farmer_id=current_farmer.id,
            question=request.message,
            answer=answer,
        ),
    )

    return {
        "answer": answer,
        "language": response_lang,
    }


@router.post("/voice")
def voice_chat(
    audio: UploadFile = File(...),
    farm_id: Optional[int] = Form(default=None),
    current_farmer=Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    suffix = Path(audio.filename or "recording.wav").suffix.lower() or ".wav"
    if suffix not in SUPPORTED_AUDIO_MIME:
        suffix = ".wav"

    temp_audio_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_audio:
            shutil.copyfileobj(audio.file, temp_audio)
            temp_audio_path = temp_audio.name

        question, stt_engine = speech_to_text(temp_audio_path, mime_type=audio.content_type)
        if not question.strip():
            return {
                "question": "",
                "answer": "",
                "audio_base64": "",
                "stt_engine": stt_engine,
            }

        detected_lang = detect_language(question)
        response_lang = detected_lang if detected_lang == "Malayalam" else (current_farmer.language or "English")

        farm = _resolve_active_farm(db, current_farmer.id, farm_id)
        activities = crud.get_farm_activities(db, farm.id) if farm else []
        reminders = crud.get_farm_reminders(db, farm.id) if farm else []

        _log_detected_activity(db, farm, question)

        answer = ask_ai(
            question=question,
            farmer=current_farmer,
            farm=farm,
            activities=activities,
            reminders=reminders,
            response_language=response_lang,
        )

        tts_lang = "ml" if response_lang == "Malayalam" else "en"
        try:
            audio_base64 = text_to_speech_base64(answer, language=tts_lang)
        except Exception:
            audio_base64 = ""

        crud.save_chat(
            db,
            schemas.ChatHistoryCreate(
                farmer_id=current_farmer.id,
                question=question,
                answer=answer,
            ),
        )

        return {
            "question": question,
            "answer": answer,
            "audio_base64": audio_base64,
            "language": response_lang,
            "stt_engine": stt_engine,
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Voice processing unavailable: {exc}")
    finally:
        if temp_audio_path and os.path.exists(temp_audio_path):
            try:
                os.remove(temp_audio_path)
            except OSError:
                pass
