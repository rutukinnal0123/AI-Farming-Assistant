import logging

from fastapi import Depends, FastAPI, Header, HTTPException
from sqlalchemy.orm import Session

import crud
import schemas
from auth import router as auth_router
from chat import router as chat_router
from database import Base, IS_SQLITE, SessionLocal, engine
from security import get_current_farmer
from services.weather_service import get_weather

logger = logging.getLogger(__name__)

# Create all database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI Farming Assistant",
    description="Multimodal RAG advisory platform for Kerala farmers",
    version="2.0.0",
)

app.include_router(auth_router)
app.include_router(chat_router)

# Mount optional CNN disease detection router if dependencies are available.
try:
    from cnn.routes import router as cnn_router

    app.include_router(cnn_router)
except Exception as exc:
    logger.info("CNN router not mounted (optional dependency unavailable): %s", exc)


# ===========================================================
# Database Dependency
# ===========================================================

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ===========================================================
# Health & Home
# ===========================================================

@app.get("/")
def home():
    return {"message": "Welcome to AI Farming Assistant"}


@app.get("/health")
def health():
    from rag.retriever import count_indexed_chunks

    return {
        "status": "ok",
        "database_backend": "sqlite" if IS_SQLITE else "postgresql",
        "rag_chunks": count_indexed_chunks(),
    }


# ===========================================================
# Weather API
# ===========================================================

@app.get("/weather/{district}")
def weather_by_district(district: str):
    data = get_weather(district)
    if data is None:
        raise HTTPException(
            status_code=503,
            detail="Weather data unavailable (configure WEATHER_API_KEY or check district name).",
        )
    return data


# ===========================================================
# Farmer APIs
# ===========================================================

@app.post("/farmers", response_model=schemas.FarmerResponse)
def create_farmer(
    farmer: schemas.FarmerCreate,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    if authorization is not None:
        raise HTTPException(
            status_code=400,
            detail="You are already logged in. Please logout before registering a new farmer.",
        )

    if crud.get_farmer_by_phone(db, farmer.phone):
        raise HTTPException(
            status_code=400,
            detail="Phone number already registered.",
        )

    return crud.create_farmer(db, farmer)


@app.get("/farmers", response_model=list[schemas.FarmerResponse])
def get_all_farmers(
    current_farmer=Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    return [current_farmer]


@app.get("/farmers/{farmer_id}", response_model=schemas.FarmerResponse)
def get_farmer(
    farmer_id: int,
    current_farmer=Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    if current_farmer.id != farmer_id:
        raise HTTPException(status_code=403, detail="Access denied.")
    farmer = crud.get_farmer(db, farmer_id)
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found.")
    return farmer


# ===========================================================
# Farm CRUD APIs (JWT-scoped)
# ===========================================================

@app.post("/farms", response_model=schemas.FarmResponse)
def create_farm(
    farm: schemas.FarmCreate,
    current_farmer=Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    return crud.create_farm(db, farm, farmer_id=current_farmer.id)


@app.get("/farms", response_model=list[schemas.FarmResponse])
def get_my_farms(
    current_farmer=Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    return crud.get_farmer_farms(db, current_farmer.id)


@app.get("/farmers/{farmer_id}/farms", response_model=list[schemas.FarmResponse])
def get_farmer_farms(
    farmer_id: int,
    current_farmer=Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    if current_farmer.id != farmer_id:
        raise HTTPException(status_code=403, detail="Access denied.")
    return crud.get_farmer_farms(db, farmer_id)


@app.put("/farms/{farm_id}", response_model=schemas.FarmResponse)
def update_farm(
    farm_id: int,
    farm_update: schemas.FarmUpdate,
    current_farmer=Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    farm = crud.get_farm(db, farm_id)
    if not farm or farm.farmer_id != current_farmer.id:
        raise HTTPException(status_code=404, detail="Farm not found.")
    return crud.update_farm(db, farm, farm_update)


@app.delete("/farms/{farm_id}")
def delete_farm(
    farm_id: int,
    current_farmer=Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    farm = crud.get_farm(db, farm_id)
    if not farm or farm.farmer_id != current_farmer.id:
        raise HTTPException(status_code=404, detail="Farm not found.")
    crud.delete_farm(db, farm)
    return {"deleted": True, "farm_id": farm_id}


# ===========================================================
# Activity APIs (JWT-scoped)
# ===========================================================

@app.post("/activities", response_model=schemas.ActivityResponse)
def create_activity(
    activity: schemas.ActivityCreate,
    current_farmer=Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    farm = crud.get_farm(db, activity.farm_id)
    if not farm or farm.farmer_id != current_farmer.id:
        raise HTTPException(status_code=404, detail="Farm not found.")
    return crud.create_activity(db, activity)


@app.get("/farms/{farm_id}/activities", response_model=list[schemas.ActivityResponse])
def get_farm_activities(
    farm_id: int,
    current_farmer=Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    farm = crud.get_farm(db, farm_id)
    if not farm or farm.farmer_id != current_farmer.id:
        raise HTTPException(status_code=404, detail="Farm not found.")
    return crud.get_farm_activities(db, farm_id)


# ===========================================================
# Reminder CRUD APIs (JWT-scoped)
# ===========================================================

@app.post("/reminders", response_model=schemas.ReminderResponse)
def create_reminder(
    reminder: schemas.ReminderCreate,
    current_farmer=Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    farm = crud.get_farm(db, reminder.farm_id)
    if not farm or farm.farmer_id != current_farmer.id:
        raise HTTPException(status_code=404, detail="Farm not found.")
    return crud.create_reminder(db, reminder)


@app.get("/farms/{farm_id}/reminders", response_model=list[schemas.ReminderResponse])
def get_farm_reminders(
    farm_id: int,
    current_farmer=Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    farm = crud.get_farm(db, farm_id)
    if not farm or farm.farmer_id != current_farmer.id:
        raise HTTPException(status_code=404, detail="Farm not found.")
    return crud.get_farm_reminders(db, farm_id)


@app.put("/reminders/{reminder_id}", response_model=schemas.ReminderResponse)
def update_reminder(
    reminder_id: int,
    reminder_update: schemas.ReminderUpdate,
    current_farmer=Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    reminder = crud.get_reminder(db, reminder_id)
    if not reminder:
        raise HTTPException(status_code=404, detail="Reminder not found.")
    farm = crud.get_farm(db, reminder.farm_id)
    if not farm or farm.farmer_id != current_farmer.id:
        raise HTTPException(status_code=404, detail="Reminder not found.")
    return crud.update_reminder(db, reminder, reminder_update)


@app.delete("/reminders/{reminder_id}")
def delete_reminder(
    reminder_id: int,
    current_farmer=Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    reminder = crud.get_reminder(db, reminder_id)
    if not reminder:
        raise HTTPException(status_code=404, detail="Reminder not found.")
    farm = crud.get_farm(db, reminder.farm_id)
    if not farm or farm.farmer_id != current_farmer.id:
        raise HTTPException(status_code=404, detail="Reminder not found.")
    crud.delete_reminder(db, reminder)
    return {"deleted": True, "reminder_id": reminder_id}


# ===========================================================
# Chat History APIs (JWT-scoped)
# ===========================================================

@app.post("/chat-history", response_model=schemas.ChatHistoryResponse)
def save_chat(
    chat: schemas.ChatHistoryCreate,
    current_farmer=Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    if chat.farmer_id != current_farmer.id:
        raise HTTPException(status_code=403, detail="Access denied.")
    return crud.save_chat(db, chat)


@app.get("/farmers/{farmer_id}/chat-history", response_model=list[schemas.ChatHistoryResponse])
def get_chat_history(
    farmer_id: int,
    current_farmer=Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    if current_farmer.id != farmer_id:
        raise HTTPException(status_code=403, detail="Access denied.")
    return crud.get_chat_history(db, farmer_id)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
